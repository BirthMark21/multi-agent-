from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from services.brand_voice_service import BrandVoiceService

router = APIRouter(prefix="/brand", tags=["brand"])


class CreateBrandVoiceRequest(BaseModel):
    name: str
    tone: str  # professional, casual, technical, friendly, humorous
    sample_texts: List[str]


@router.get("")
async def list_brand_voices(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List all brand voices for the user."""
    svc = BrandVoiceService(db)
    voices = await svc.get_brand_voices(current_user.id)
    return {
        "brand_voices": [
            {
                "id": str(v.id),
                "name": v.name,
                "tone": v.tone,
                "sample_count": len(v.sample_texts or []),
                "active": v.active,
                "model_path": v.model_path,
                "created_at": v.created_at,
            }
            for v in voices
        ]
    }


@router.post("/upload-samples", status_code=201)
async def upload_brand_samples(
    body: CreateBrandVoiceRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Upload brand voice samples to create a new brand voice profile."""
    if len(body.sample_texts) < 3:
        raise HTTPException(status_code=400, detail="Provide at least 3 sample texts")

    svc = BrandVoiceService(db)
    voice = await svc.create_brand_voice(
        current_user.id, body.name, body.tone, body.sample_texts
    )

    # Index into ChromaDB for RAG
    await svc.index_samples_to_chroma(voice.id, current_user.id)

    return {
        "id": str(voice.id),
        "name": voice.name,
        "tone": voice.tone,
        "sample_count": len(voice.sample_texts),
    }


@router.post("/{brand_voice_id}/fine-tune")
async def trigger_fine_tuning(
    brand_voice_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Trigger LoRA fine-tuning job for brand voice."""
    svc = BrandVoiceService(db)
    try:
        result = await svc.trigger_fine_tuning(brand_voice_id, current_user.id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/status")
async def get_fine_tuning_status(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get fine-tuning job status."""
    from infrastructure.queue.celery_worker import celery_app
    # Check active tasks
    inspect = celery_app.control.inspect()
    active = inspect.active() or {}
    fine_tune_tasks = [
        task for worker_tasks in active.values()
        for task in worker_tasks
        if task.get("name") == "fine_tune_brand_voice"
    ]
    return {
        "active_jobs": len(fine_tune_tasks),
        "jobs": fine_tune_tasks,
    }


@router.post("/{brand_voice_id}/activate")
async def activate_brand_voice(
    brand_voice_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Set a brand voice as active."""
    svc = BrandVoiceService(db)
    await svc.set_active(brand_voice_id, current_user.id)
    return {"status": "activated"}


@router.delete("/{brand_voice_id}")
async def delete_brand_voice(
    brand_voice_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Delete a brand voice profile."""
    from sqlalchemy import select
    from infrastructure.db.models import BrandVoiceModel

    result = await db.execute(
        select(BrandVoiceModel).where(
            BrandVoiceModel.id == brand_voice_id,
            BrandVoiceModel.user_id == current_user.id,
        )
    )
    bv = result.scalar_one_or_none()
    if not bv:
        raise HTTPException(status_code=404, detail="Brand voice not found")

    await db.delete(bv)
    await db.commit()
    return {"status": "deleted"}
