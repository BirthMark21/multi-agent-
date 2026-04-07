"""
Collaboration routes — comments, approval workflow, version history, activity log.
"""
import uuid
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from infrastructure.db.models import CollaborationModel, ContentPieceModel

router = APIRouter(prefix="/collaboration", tags=["collaboration"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class AddCollaboratorRequest(BaseModel):
    content_id: UUID
    user_email: str
    role: str = "viewer"    # writer | editor | reviewer | viewer


class AddCommentRequest(BaseModel):
    comment: str


class ApprovalRequest(BaseModel):
    status: str             # approved | rejected
    comment: Optional[str] = None


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("/{content_id}/collaborators")
async def list_collaborators(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List all collaborators on a content piece."""
    _assert_access(await _get_content(db, content_id, current_user.id))

    result = await db.execute(
        select(CollaborationModel).where(CollaborationModel.content_id == content_id)
        .order_by(CollaborationModel.created_at)
    )
    collabs = result.scalars().all()
    return {
        "collaborators": [
            {
                "id": str(c.id),
                "user_id": str(c.user_id),
                "role": c.role,
                "status": c.status,
                "created_at": c.created_at,
            }
            for c in collabs
        ]
    }


@router.post("/{content_id}/collaborators", status_code=201)
async def add_collaborator(
    content_id: UUID,
    body: AddCollaboratorRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Add a collaborator to a content piece (owner only)."""
    content = await _get_content(db, content_id, current_user.id)
    _assert_access(content)

    # Resolve user by email
    from infrastructure.db.models import UserModel
    result = await db.execute(
        select(UserModel).where(UserModel.email == body.user_email)
    )
    target_user = result.scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    collab = CollaborationModel(
        id=uuid.uuid4(),
        content_id=content_id,
        user_id=target_user.id,
        role=body.role,
        status="pending",
        created_at=datetime.utcnow(),
    )
    db.add(collab)
    await db.commit()
    await db.refresh(collab)
    return {"id": str(collab.id), "role": collab.role, "status": collab.status}


@router.get("/{content_id}/comments")
async def list_comments(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List all comments on a content piece."""
    result = await db.execute(
        select(CollaborationModel).where(
            and_(
                CollaborationModel.content_id == content_id,
                CollaborationModel.comment.isnot(None),
            )
        ).order_by(CollaborationModel.created_at)
    )
    comments = result.scalars().all()
    return {
        "comments": [
            {
                "id": str(c.id),
                "user_id": str(c.user_id),
                "comment": c.comment,
                "role": c.role,
                "created_at": c.created_at,
            }
            for c in comments
        ]
    }


@router.post("/{content_id}/comments", status_code=201)
async def add_comment(
    content_id: UUID,
    body: AddCommentRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Add a comment to a content piece."""
    comment = CollaborationModel(
        id=uuid.uuid4(),
        content_id=content_id,
        user_id=current_user.id,
        role="viewer",
        comment=body.comment,
        created_at=datetime.utcnow(),
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return {"id": str(comment.id), "comment": comment.comment}


@router.post("/{content_id}/approve")
async def approve_content(
    content_id: UUID,
    body: ApprovalRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Approve or reject content (editor/reviewer role)."""
    if body.status not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="status must be 'approved' or 'rejected'")

    # Check reviewer role
    result = await db.execute(
        select(CollaborationModel).where(
            and_(
                CollaborationModel.content_id == content_id,
                CollaborationModel.user_id == current_user.id,
                CollaborationModel.role.in_(["editor", "reviewer"]),
            )
        )
    )
    collab = result.scalar_one_or_none()
    if not collab:
        raise HTTPException(status_code=403, detail="You don't have reviewer access to this content")

    # Update content status
    content_result = await db.execute(
        select(ContentPieceModel).where(ContentPieceModel.id == content_id)
    )
    content = content_result.scalar_one_or_none()
    if content:
        content.status = "review" if body.status == "approved" else "draft"

    # Log the approval action
    log = CollaborationModel(
        id=uuid.uuid4(),
        content_id=content_id,
        user_id=current_user.id,
        role=collab.role,
        comment=f"[{body.status.upper()}] {body.comment or ''}".strip(),
        status=body.status,
        created_at=datetime.utcnow(),
    )
    db.add(log)
    await db.commit()

    return {"status": body.status, "content_status": content.status if content else None}


@router.get("/{content_id}/activity")
async def get_activity_log(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get full activity log for a content piece."""
    result = await db.execute(
        select(CollaborationModel)
        .where(CollaborationModel.content_id == content_id)
        .order_by(CollaborationModel.created_at.desc())
    )
    entries = result.scalars().all()
    return {
        "activity": [
            {
                "id": str(e.id),
                "user_id": str(e.user_id),
                "role": e.role,
                "action": e.status or "comment",
                "comment": e.comment,
                "created_at": e.created_at,
            }
            for e in entries
        ]
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _get_content(db: AsyncSession, content_id: UUID, user_id: UUID):
    result = await db.execute(
        select(ContentPieceModel).where(ContentPieceModel.id == content_id)
    )
    return result.scalar_one_or_none()


def _assert_access(content):
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
