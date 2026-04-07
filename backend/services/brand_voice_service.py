import json
from pathlib import Path
from typing import List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.db.models import BrandVoiceModel

logger = structlog.get_logger()


class BrandVoiceService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_brand_voice(
        self,
        user_id: UUID,
        name: str,
        tone: str,
        sample_texts: List[str],
    ) -> BrandVoiceModel:
        brand_voice = BrandVoiceModel(
            user_id=user_id,
            name=name,
            tone=tone,
            sample_texts=sample_texts,
            active=False,
        )
        self.db.add(brand_voice)
        await self.db.commit()
        await self.db.refresh(brand_voice)
        logger.info("brand_voice_created", id=str(brand_voice.id), name=name)
        return brand_voice

    async def get_brand_voices(self, user_id: UUID) -> List[BrandVoiceModel]:
        result = await self.db.execute(
            select(BrandVoiceModel).where(BrandVoiceModel.user_id == user_id)
        )
        return result.scalars().all()

    async def get_active_brand_voice(self, user_id: UUID) -> Optional[BrandVoiceModel]:
        result = await self.db.execute(
            select(BrandVoiceModel).where(
                BrandVoiceModel.user_id == user_id,
                BrandVoiceModel.active == True,
            )
        )
        return result.scalar_one_or_none()

    async def set_active(self, brand_voice_id: UUID, user_id: UUID) -> None:
        # Deactivate all
        result = await self.db.execute(
            select(BrandVoiceModel).where(BrandVoiceModel.user_id == user_id)
        )
        for bv in result.scalars().all():
            bv.active = False

        # Activate selected
        result = await self.db.execute(
            select(BrandVoiceModel).where(
                BrandVoiceModel.id == brand_voice_id,
                BrandVoiceModel.user_id == user_id,
            )
        )
        bv = result.scalar_one_or_none()
        if bv:
            bv.active = True

        await self.db.commit()

    async def trigger_fine_tuning(self, brand_voice_id: UUID, user_id: UUID) -> dict:
        """Trigger fine-tuning job via Celery."""
        result = await self.db.execute(
            select(BrandVoiceModel).where(
                BrandVoiceModel.id == brand_voice_id,
                BrandVoiceModel.user_id == user_id,
            )
        )
        bv = result.scalar_one_or_none()
        if not bv:
            raise ValueError("Brand voice not found")

        if len(bv.sample_texts) < 5:
            raise ValueError("Need at least 5 sample texts for fine-tuning")

        from infrastructure.queue.celery_worker import celery_app
        task = celery_app.send_task(
            "fine_tune_brand_voice",
            args=[str(brand_voice_id), bv.sample_texts, bv.tone],
        )

        logger.info("fine_tuning_triggered", brand_voice_id=str(brand_voice_id), task_id=task.id)
        return {"task_id": task.id, "status": "queued"}

    async def get_rag_context(self, user_id: UUID, query: str) -> str:
        """Get brand voice context via ChromaDB RAG."""
        try:
            import chromadb
            from config.settings import settings

            client = chromadb.HttpClient(host=settings.CHROMA_HOST, port=settings.CHROMA_PORT)
            collection_name = f"brand_voice_{user_id}"

            try:
                collection = client.get_collection(collection_name)
                results = collection.query(query_texts=[query], n_results=3)
                docs = results.get("documents", [[]])[0]
                return "\n---\n".join(docs)
            except Exception:
                return ""
        except Exception as e:
            logger.error("rag_context_failed", error=str(e))
            return ""

    async def index_samples_to_chroma(self, brand_voice_id: UUID, user_id: UUID) -> None:
        """Index brand voice samples into ChromaDB for RAG."""
        result = await self.db.execute(
            select(BrandVoiceModel).where(BrandVoiceModel.id == brand_voice_id)
        )
        bv = result.scalar_one_or_none()
        if not bv:
            return

        try:
            import chromadb
            from config.settings import settings

            client = chromadb.HttpClient(host=settings.CHROMA_HOST, port=settings.CHROMA_PORT)
            collection_name = f"brand_voice_{user_id}"

            try:
                client.delete_collection(collection_name)
            except Exception:
                pass

            collection = client.create_collection(collection_name)
            collection.add(
                documents=bv.sample_texts,
                ids=[f"sample_{i}" for i in range(len(bv.sample_texts))],
            )
            logger.info("brand_voice_indexed", brand_voice_id=str(brand_voice_id))
        except Exception as e:
            logger.error("chroma_indexing_failed", error=str(e))
