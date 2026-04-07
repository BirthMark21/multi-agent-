"""
Brand Theme routes — CRUD + theme generation for PPT, video, and podcast agents.
"""
import uuid
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user, get_llm_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.models import BrandThemeModel
from infrastructure.cache.redis_client import get_redis

router = APIRouter(prefix="/themes", tags=["themes"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class CreateThemeRequest(BaseModel):
    name: str
    brand_tone: str = "modern"          # modern | corporate | bold | minimal | friendly
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None
    accent_color: Optional[str] = None
    background_color: Optional[str] = None
    text_color: Optional[str] = None
    font_heading: Optional[str] = None
    font_body: Optional[str] = None
    logo_path: Optional[str] = None
    # PPT
    slide_layout: Optional[str] = "modern"
    slide_transition: Optional[str] = "fade"
    # Video
    video_intro_path: Optional[str] = None
    video_outro_path: Optional[str] = None
    video_bg_music_path: Optional[str] = None
    lower_third_style: Optional[str] = "minimal"
    # Audio / Podcast
    tts_voice: Optional[str] = "en-US-Neural2-D"
    podcast_intro_path: Optional[str] = None
    podcast_outro_path: Optional[str] = None
    podcast_bg_music_path: Optional[str] = None


class UpdateThemeRequest(BaseModel):
    name: Optional[str] = None
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None
    accent_color: Optional[str] = None
    background_color: Optional[str] = None
    text_color: Optional[str] = None
    font_heading: Optional[str] = None
    font_body: Optional[str] = None
    slide_layout: Optional[str] = None
    slide_transition: Optional[str] = None
    lower_third_style: Optional[str] = None
    tts_voice: Optional[str] = None


class GenerateThemeRequest(BaseModel):
    brand_name: str
    brand_tone: str = "modern"
    research_task_id: Optional[UUID] = None
    target_formats: list[str] = ["ppt", "video", "podcast"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _model_to_dict(t: BrandThemeModel) -> dict:
    return {
        "id": str(t.id),
        "name": t.name,
        "colors": {
            "primary": t.primary_color,
            "secondary": t.secondary_color,
            "accent": t.accent_color,
            "background": t.background_color,
            "text": t.text_color,
        },
        "typography": {"heading": t.font_heading, "body": t.font_body},
        "logo_path": t.logo_path,
        "ppt": {"slide_layout": t.slide_layout, "slide_transition": t.slide_transition},
        "video": {
            "intro_path": t.video_intro_path,
            "outro_path": t.video_outro_path,
            "bg_music_path": t.video_bg_music_path,
            "lower_third_style": t.lower_third_style,
        },
        "audio": {
            "tts_voice": t.tts_voice,
            "intro_path": t.podcast_intro_path,
            "outro_path": t.podcast_outro_path,
            "bg_music_path": t.podcast_bg_music_path,
        },
        "active": t.active,
        "created_at": t.created_at,
        "updated_at": t.updated_at,
    }


# ── Routes ────────────────────────────────────────────────────────────────────

@router.get("")
async def list_themes(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List all brand themes for the current user."""
    result = await db.execute(
        select(BrandThemeModel)
        .where(BrandThemeModel.user_id == current_user.id)
        .order_by(BrandThemeModel.created_at.desc())
    )
    themes = result.scalars().all()
    return {"themes": [_model_to_dict(t) for t in themes]}


@router.post("", status_code=201)
async def create_theme(
    body: CreateThemeRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Create a new brand theme."""
    theme = BrandThemeModel(
        id=uuid.uuid4(),
        user_id=current_user.id,
        name=body.name,
        primary_color=body.primary_color or "#4F46E5",
        secondary_color=body.secondary_color or "#7C3AED",
        accent_color=body.accent_color or "#06B6D4",
        background_color=body.background_color or "#FFFFFF",
        text_color=body.text_color or "#111827",
        font_heading=body.font_heading or "Calibri",
        font_body=body.font_body or "Calibri",
        logo_path=body.logo_path,
        slide_layout=body.slide_layout or "modern",
        slide_transition=body.slide_transition or "fade",
        video_intro_path=body.video_intro_path,
        video_outro_path=body.video_outro_path,
        video_bg_music_path=body.video_bg_music_path,
        lower_third_style=body.lower_third_style or "minimal",
        tts_voice=body.tts_voice or "en-US-Neural2-D",
        podcast_intro_path=body.podcast_intro_path,
        podcast_outro_path=body.podcast_outro_path,
        podcast_bg_music_path=body.podcast_bg_music_path,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(theme)
    await db.commit()
    await db.refresh(theme)
    return _model_to_dict(theme)


@router.get("/{theme_id}")
async def get_theme(
    theme_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    result = await db.execute(
        select(BrandThemeModel).where(
            BrandThemeModel.id == theme_id,
            BrandThemeModel.user_id == current_user.id,
        )
    )
    theme = result.scalar_one_or_none()
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")
    return _model_to_dict(theme)


@router.put("/{theme_id}")
async def update_theme(
    theme_id: UUID,
    body: UpdateThemeRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    result = await db.execute(
        select(BrandThemeModel).where(
            BrandThemeModel.id == theme_id,
            BrandThemeModel.user_id == current_user.id,
        )
    )
    theme = result.scalar_one_or_none()
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")

    for field, value in body.model_dump(exclude_none=True).items():
        # Map request fields to model fields
        model_field = {
            "primary_color": "primary_color",
            "secondary_color": "secondary_color",
            "accent_color": "accent_color",
            "background_color": "background_color",
            "text_color": "text_color",
        }.get(field, field)
        setattr(theme, model_field, value)

    theme.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(theme)
    return _model_to_dict(theme)


@router.delete("/{theme_id}", status_code=204)
async def delete_theme(
    theme_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    result = await db.execute(
        select(BrandThemeModel).where(
            BrandThemeModel.id == theme_id,
            BrandThemeModel.user_id == current_user.id,
        )
    )
    theme = result.scalar_one_or_none()
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")
    await db.delete(theme)
    await db.commit()


@router.post("/{theme_id}/activate")
async def activate_theme(
    theme_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Set a theme as the active default."""
    # Deactivate all
    result = await db.execute(
        select(BrandThemeModel).where(BrandThemeModel.user_id == current_user.id)
    )
    for t in result.scalars().all():
        t.active = False

    # Activate selected
    result = await db.execute(
        select(BrandThemeModel).where(
            BrandThemeModel.id == theme_id,
            BrandThemeModel.user_id == current_user.id,
        )
    )
    theme = result.scalar_one_or_none()
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")
    theme.active = True
    await db.commit()
    return {"status": "activated", "id": str(theme_id)}


@router.post("/generate", status_code=201)
async def generate_theme(
    body: GenerateThemeRequest,
    db: AsyncSession = Depends(get_db_session),
    llm=Depends(get_llm_provider),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    """Use ThemeAgent to auto-generate a brand theme from research context."""
    from agents.theme_agent import ThemeAgent
    from infrastructure.db.postgres_repository import PostgresTaskRepository

    report_data = {}
    if body.research_task_id:
        repo = PostgresTaskRepository(db)
        report = await repo.get_report(body.research_task_id)
        if report:
            report_data = {
                "title": report.title,
                "summary": report.summary,
            }

    agent = ThemeAgent(llm, redis)
    state = {
        "brand_name": body.brand_name,
        "brand_tone": body.brand_tone,
        "target_formats": body.target_formats,
        "report_data": report_data,
    }
    result = await agent.execute(state)
    theme_spec = result["theme_spec"]
    colors = theme_spec["colors"]
    typo = theme_spec["typography"]

    theme = BrandThemeModel(
        id=uuid.uuid4(),
        user_id=current_user.id,
        name=f"{body.brand_name} — {body.brand_tone}",
        primary_color=colors["primary"],
        secondary_color=colors["secondary"],
        accent_color=colors["accent"],
        background_color=colors["background"],
        text_color=colors["text"],
        font_heading=typo["heading"],
        font_body=typo["body"],
        slide_layout=theme_spec["ppt"]["slide_layout"],
        slide_transition=theme_spec["ppt"]["slide_transition"],
        lower_third_style=theme_spec["video"]["lower_third_style"],
        tts_voice=theme_spec["audio"]["tts_voice"],
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(theme)
    await db.commit()
    await db.refresh(theme)

    return {**_model_to_dict(theme), "theme_css": result.get("theme_css", "")}
