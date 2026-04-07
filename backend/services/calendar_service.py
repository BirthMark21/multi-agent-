from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.db.models import ContentPieceModel
from infrastructure.queue.celery_worker import celery_app

logger = structlog.get_logger()


class CalendarService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def schedule_content(
        self,
        content_id: UUID,
        scheduled_at: datetime,
        platform: str,
        user_id: UUID,
    ) -> ContentPieceModel:
        result = await self.db.execute(
            select(ContentPieceModel).where(
                ContentPieceModel.id == content_id,
                ContentPieceModel.user_id == user_id,
            )
        )
        content = result.scalar_one_or_none()
        if not content:
            raise ValueError("Content not found")

        content.scheduled_at = scheduled_at
        content.platform = platform
        content.status = "scheduled"
        await self.db.commit()
        await self.db.refresh(content)

        # Schedule Celery task
        eta = scheduled_at
        celery_app.send_task(
            "publish_scheduled_content",
            args=[str(content_id), platform],
            eta=eta,
        )

        logger.info("content_scheduled", content_id=str(content_id), scheduled_at=scheduled_at)
        return content

    async def get_calendar(
        self,
        user_id: UUID,
        start_date: datetime,
        end_date: datetime,
    ) -> List[dict]:
        result = await self.db.execute(
            select(ContentPieceModel).where(
                and_(
                    ContentPieceModel.user_id == user_id,
                    ContentPieceModel.scheduled_at >= start_date,
                    ContentPieceModel.scheduled_at <= end_date,
                )
            ).order_by(ContentPieceModel.scheduled_at)
        )
        items = result.scalars().all()

        return [
            {
                "id": str(c.id),
                "title": c.title,
                "format": c.format,
                "status": c.status,
                "platform": c.platform,
                "scheduled_at": c.scheduled_at.isoformat() if c.scheduled_at else None,
                "published_at": c.published_at.isoformat() if c.published_at else None,
            }
            for c in items
        ]

    async def bulk_schedule(
        self,
        content_ids: List[UUID],
        start_date: datetime,
        interval_hours: int,
        platform: str,
        user_id: UUID,
    ) -> List[dict]:
        scheduled = []
        for i, content_id in enumerate(content_ids):
            scheduled_at = start_date + timedelta(hours=interval_hours * i)
            try:
                content = await self.schedule_content(content_id, scheduled_at, platform, user_id)
                scheduled.append({
                    "id": str(content.id),
                    "title": content.title,
                    "scheduled_at": scheduled_at.isoformat(),
                })
            except Exception as e:
                logger.error("bulk_schedule_item_failed", content_id=str(content_id), error=str(e))

        return scheduled

    async def reschedule(
        self,
        content_id: UUID,
        new_scheduled_at: datetime,
        user_id: UUID,
    ) -> ContentPieceModel:
        return await self.schedule_content(content_id, new_scheduled_at, None, user_id)

    async def unschedule(self, content_id: UUID, user_id: UUID) -> None:
        result = await self.db.execute(
            select(ContentPieceModel).where(
                ContentPieceModel.id == content_id,
                ContentPieceModel.user_id == user_id,
            )
        )
        content = result.scalar_one_or_none()
        if content:
            content.scheduled_at = None
            content.status = "draft"
            await self.db.commit()
