from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID

import structlog
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.db.models import AnalyticsModel, ContentPieceModel

logger = structlog.get_logger()


class AnalyticsService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def record_event(
        self,
        content_id: UUID,
        event_type: str,  # view, click, share, conversion
        count: int = 1,
    ) -> None:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        result = await self.db.execute(
            select(AnalyticsModel).where(
                and_(
                    AnalyticsModel.content_id == content_id,
                    AnalyticsModel.date == today,
                )
            )
        )
        record = result.scalar_one_or_none()

        if not record:
            record = AnalyticsModel(content_id=content_id, date=today)
            self.db.add(record)

        if event_type == "view":
            record.views = (record.views or 0) + count
        elif event_type == "click":
            record.clicks = (record.clicks or 0) + count
        elif event_type == "share":
            record.shares = (record.shares or 0) + count
        elif event_type == "conversion":
            record.conversions = (record.conversions or 0) + count

        await self.db.commit()

    async def get_content_analytics(
        self,
        content_id: UUID,
        days: int = 30,
    ) -> dict:
        since = datetime.utcnow() - timedelta(days=days)

        result = await self.db.execute(
            select(AnalyticsModel).where(
                and_(
                    AnalyticsModel.content_id == content_id,
                    AnalyticsModel.date >= since,
                )
            ).order_by(AnalyticsModel.date)
        )
        records = result.scalars().all()

        totals = {
            "views": sum(r.views or 0 for r in records),
            "clicks": sum(r.clicks or 0 for r in records),
            "shares": sum(r.shares or 0 for r in records),
            "conversions": sum(r.conversions or 0 for r in records),
        }

        daily = [
            {
                "date": r.date.isoformat(),
                "views": r.views or 0,
                "clicks": r.clicks or 0,
                "shares": r.shares or 0,
                "conversions": r.conversions or 0,
            }
            for r in records
        ]

        ctr = (totals["clicks"] / totals["views"] * 100) if totals["views"] > 0 else 0

        return {
            "content_id": str(content_id),
            "period_days": days,
            "totals": totals,
            "ctr": round(ctr, 2),
            "daily": daily,
        }

    async def get_overview(self, user_id: UUID, days: int = 30) -> dict:
        since = datetime.utcnow() - timedelta(days=days)

        # Single query: Get all user content with analytics aggregated
        result = await self.db.execute(
            select(
                ContentPieceModel.id,
                ContentPieceModel.title,
                ContentPieceModel.format,
                func.sum(AnalyticsModel.views).label("views"),
                func.sum(AnalyticsModel.clicks).label("clicks"),
                func.sum(AnalyticsModel.shares).label("shares"),
                func.sum(AnalyticsModel.conversions).label("conversions"),
            )
            .join(AnalyticsModel, ContentPieceModel.id == AnalyticsModel.content_id, isouter=True)
            .where(
                and_(
                    ContentPieceModel.user_id == user_id,
                    AnalyticsModel.date >= since,
                )
            )
            .group_by(ContentPieceModel.id, ContentPieceModel.title, ContentPieceModel.format)
            .order_by(func.sum(AnalyticsModel.views).desc())
        )
        rows = result.all()

        if not rows:
            return {
                "period_days": days,
                "total_views": 0,
                "total_clicks": 0,
                "total_shares": 0,
                "total_content": 0,
                "top_content": []
            }

        # Calculate totals and format response
        total_views = sum(r.views or 0 for r in rows)
        total_clicks = sum(r.clicks or 0 for r in rows)
        total_shares = sum(r.shares or 0 for r in rows)

        # Top performing content (already sorted)
        top_content = [
            {
                "id": str(row.id),
                "title": row.title,
                "format": row.format,
                "views": row.views or 0,
                "clicks": row.clicks or 0,
                "shares": row.shares or 0,
            }
            for row in rows[:10]
        ]

        logger.info(
            "analytics_overview_retrieved",
            user_id=str(user_id),
            total_views=total_views,
            content_count=len(rows)
        )

        return {
            "period_days": days,
            "total_views": total_views,
            "total_clicks": total_clicks,
            "total_shares": total_shares,
            "total_content": len(rows),
            "top_content": top_content,
        }
