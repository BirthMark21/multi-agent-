from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


class RecordEventRequest(BaseModel):
    event_type: str  # view, click, share, conversion
    count: int = 1


@router.get("/overview")
async def get_overview(
    days: int = 30,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get analytics overview for all user content."""
    svc = AnalyticsService(db)
    return await svc.get_overview(current_user.id, days)


@router.get("/content/{content_id}")
async def get_content_analytics(
    content_id: UUID,
    days: int = 30,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get analytics for a specific content piece."""
    svc = AnalyticsService(db)
    return await svc.get_content_analytics(content_id, days)


@router.post("/content/{content_id}/event")
async def record_event(
    content_id: UUID,
    body: RecordEventRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Record an analytics event (view, click, share, conversion)."""
    svc = AnalyticsService(db)
    await svc.record_event(content_id, body.event_type, body.count)
    return {"status": "recorded"}
