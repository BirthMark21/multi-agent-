from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.db.models import ContentPieceModel
from core.interfaces.llm_provider import LLMProvider
from infrastructure.cache.redis_client import RedisClient

logger = structlog.get_logger()


class RepurposeService:
    def __init__(self, db: AsyncSession, llm: LLMProvider, redis: RedisClient):
        self.db = db
        self.llm = llm
        self.redis = redis

    async def repurpose(
        self,
        content_id: UUID,
        target_format: str,
        user_id: UUID,
        options: Optional[dict] = None,
    ) -> ContentPieceModel:
        result = await self.db.execute(
            select(ContentPieceModel).where(
                ContentPieceModel.id == content_id,
                ContentPieceModel.user_id == user_id,
            )
        )
        source = result.scalar_one_or_none()
        if not source:
            raise ValueError("Content not found")

        options = options or {}
        repurposed_content = await self._convert(source, target_format, options)

        new_piece = ContentPieceModel(
            research_task_id=source.research_task_id,
            user_id=user_id,
            title=f"{source.title} [{target_format}]",
            content=repurposed_content,
            format=target_format,
            tone=source.tone,
            status="draft",
        )
        self.db.add(new_piece)
        await self.db.commit()
        await self.db.refresh(new_piece)
        return new_piece

    async def _convert(self, source: ContentPieceModel, target_format: str, options: dict) -> str:
        from agents.repurpose_agents import (
            BlogToThreadAgent, ResearchToCarouselAgent,
            VideoToArticleAgent, LongToShortAgent,
        )

        state = {
            "blog_content": source.content,
            "title": source.title,
            **options,
        }

        if target_format == "twitter_thread":
            agent = BlogToThreadAgent(self.llm, self.redis)
            result = await agent.execute(state)
            return result.get("thread_content", "")

        elif target_format in ("linkedin_carousel", "instagram_carousel"):
            agent = ResearchToCarouselAgent(self.llm, self.redis)
            state["platform"] = target_format.split("_")[0]
            result = await agent.execute(state)
            return result.get("carousel_content", "")

        elif target_format == "blog" and source.format == "video_script":
            agent = VideoToArticleAgent(self.llm, self.redis)
            state["transcript"] = source.content
            result = await agent.execute(state)
            return result.get("blog_content", "")

        elif target_format in ("summary", "excerpt", "tldr"):
            agent = LongToShortAgent(self.llm, self.redis)
            state["target_format"] = target_format
            result = await agent.execute(state)
            return result.get("shortened_content", "")

        else:
            # Generic repurpose via LLM
            from config.settings import settings
            prompt = f"""Convert this {source.format} content into {target_format} format.

CONTENT:
{source.content[:4000]}

Generate the {target_format} version:"""
            return await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
