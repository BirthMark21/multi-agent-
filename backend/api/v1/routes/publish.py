from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentPieceModel, PublishLogModel
from services.publisher_service import PublisherService

router = APIRouter(prefix="/publish", tags=["publish"])


class PublishRequest(BaseModel):
    platform: str  # wordpress, medium, ghost, devto, hashnode
    status: str = "draft"  # draft, published
    tags: Optional[list[str]] = None


@router.post("/{content_id}/wordpress")
async def publish_to_wordpress(
    content_id: UUID,
    body: PublishRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Publish content to WordPress."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    publisher = PublisherService()
    result = await publisher.publish_to_wordpress(
        title=content.title,
        content=content.content,
        status=body.status,
    )
    
    # Log publish attempt
    log = PublishLogModel(
        content_id=content_id,
        platform="wordpress",
        status="success" if result["success"] else "failed",
        external_id=result.get("external_id"),
        published_at=datetime.utcnow() if result["success"] else None,
        error=result.get("error"),
    )
    
    db.add(log)
    
    if result["success"]:
        content.status = "published"
        content.platform = "wordpress"
        content.external_url = result.get("url")
        content.published_at = datetime.utcnow()
    
    await db.commit()
    
    return result


@router.post("/{content_id}/medium")
async def publish_to_medium(
    content_id: UUID,
    body: PublishRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Publish content to Medium."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    publisher = PublisherService()
    result = await publisher.publish_to_medium(
        title=content.title,
        content=content.content,
        tags=body.tags or [],
        publish_status=body.status,
    )
    
    # Log publish attempt
    log = PublishLogModel(
        content_id=content_id,
        platform="medium",
        status="success" if result["success"] else "failed",
        external_id=result.get("external_id"),
        published_at=datetime.utcnow() if result["success"] else None,
        error=result.get("error"),
    )
    
    db.add(log)
    
    if result["success"]:
        content.status = "published"
        content.platform = "medium"
        content.external_url = result.get("url")
        content.published_at = datetime.utcnow()
    
    await db.commit()
    
    return result


@router.post("/{content_id}/ghost")
async def publish_to_ghost(
    content_id: UUID,
    body: PublishRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Publish content to Ghost."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    publisher = PublisherService()
    result = await publisher.publish_to_ghost(
        title=content.title,
        content=content.content,
        status=body.status,
        tags=body.tags or [],
    )
    
    # Log publish attempt
    log = PublishLogModel(
        content_id=content_id,
        platform="ghost",
        status="success" if result["success"] else "failed",
        external_id=result.get("external_id"),
        published_at=datetime.utcnow() if result["success"] else None,
        error=result.get("error"),
    )
    
    db.add(log)
    
    if result["success"]:
        content.status = "published"
        content.platform = "ghost"
        content.external_url = result.get("url")
        content.published_at = datetime.utcnow()
    
    await db.commit()
    
    return result


@router.post("/{content_id}/devto")
async def publish_to_devto(
    content_id: UUID,
    body: PublishRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Publish content to Dev.to."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    publisher = PublisherService()
    result = await publisher.publish_to_devto(
        title=content.title,
        content=content.content,
        tags=body.tags or [],
        published=(body.status == "published"),
    )
    
    # Log publish attempt
    log = PublishLogModel(
        content_id=content_id,
        platform="devto",
        status="success" if result["success"] else "failed",
        external_id=result.get("external_id"),
        published_at=datetime.utcnow() if result["success"] else None,
        error=result.get("error"),
    )
    
    db.add(log)
    
    if result["success"]:
        content.status = "published"
        content.platform = "devto"
        content.external_url = result.get("url")
        content.published_at = datetime.utcnow()
    
    await db.commit()
    
    return result


@router.get("/{content_id}/logs")
async def get_publish_logs(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get publish logs for content."""
    # Verify content ownership
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Get logs
    result = await db.execute(
        select(PublishLogModel).where(PublishLogModel.content_id == content_id)
        .order_by(PublishLogModel.created_at.desc())
    )
    logs = result.scalars().all()
    
    return {
        "logs": [
            {
                "id": str(log.id),
                "platform": log.platform,
                "status": log.status,
                "external_id": log.external_id,
                "published_at": log.published_at,
                "error": log.error,
                "created_at": log.created_at,
            }
            for log in logs
        ]
    }
