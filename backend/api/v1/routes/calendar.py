from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar"])


class ScheduleRequest(BaseModel):
    content_id: UUID
    scheduled_at: datetime
    platform: str


class BulkScheduleRequest(BaseModel):
    content_ids: List[UUID]
    start_date: datetime
    interval_hours: int = 24
    platform: str


class RescheduleRequest(BaseModel):
    new_scheduled_at: datetime


@router.get("")
async def get_calendar(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get content calendar for date range."""
    if not start_date:
        start_date = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    if not end_date:
        # Default to 30 days from start
        from datetime import timedelta
        end_date = start_date + timedelta(days=30)

    svc = CalendarService(db)
    items = await svc.get_calendar(current_user.id, start_date, end_date)
    return {"items": items, "start_date": start_date, "end_date": end_date}


@router.post("/schedule")
async def schedule_content(
    body: ScheduleRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Schedule a content piece for publishing."""
    svc = CalendarService(db)
    try:
        content = await svc.schedule_content(
            body.content_id, body.scheduled_at, body.platform, current_user.id
        )
        return {
            "id": str(content.id),
            "title": content.title,
            "scheduled_at": content.scheduled_at,
            "platform": content.platform,
            "status": content.status,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/bulk-schedule")
async def bulk_schedule(
    body: BulkScheduleRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Bulk schedule multiple content pieces."""
    svc = CalendarService(db)
    scheduled = await svc.bulk_schedule(
        body.content_ids,
        body.start_date,
        body.interval_hours,
        body.platform,
        current_user.id,
    )
    return {"scheduled": scheduled, "count": len(scheduled)}


@router.put("/{content_id}/reschedule")
async def reschedule_content(
    content_id: UUID,
    body: RescheduleRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Reschedule a content piece."""
    svc = CalendarService(db)
    try:
        content = await svc.reschedule(content_id, body.new_scheduled_at, current_user.id)
        return {"id": str(content.id), "scheduled_at": content.scheduled_at}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{content_id}/unschedule")
async def unschedule_content(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Remove content from schedule."""
    svc = CalendarService(db)
    await svc.unschedule(content_id, current_user.id)
    return {"status": "unscheduled"}
