"""
Video production routes — generate full video production packages using VideoAgent.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user, get_llm_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentPieceModel, BrandThemeModel, VideoAssetModel
from infrastructure.cache.redis_client import get_redis
from infrastructure.db.postgres_repository import PostgresTaskRepository

router = APIRouter(prefix="/video", tags=["video"])


class GenerateVideoRequest(BaseModel):
    research_task_id: UUID
    video_type: str = "explainer"       # explainer | short | reel | slideshow | documentary
    duration_min: int = 5
    tone: str = "engaging"
    target_platform: str = "youtube"    # youtube | tiktok | instagram | linkedin
    theme_id: Optional[UUID] = None


class GenerateScriptRequest(BaseModel):
    research_task_id: UUID
    video_length: int = 10
    tone: str = "engaging"
    theme_id: Optional[UUID] = None


@router.post("/generate", status_code=201)
async def generate_video_production(
    body: GenerateVideoRequest,
    db: AsyncSession = Depends(get_db_session),
    llm=Depends(get_llm_provider),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    """Generate a full video production package (scenes, voiceover, captions, manifest)."""
    repo = PostgresTaskRepository(db)
    report = await repo.get_report(body.research_task_id)
    if not report:
        raise HTTPException(status_code=404, detail="Research report not found")

    report_data = {
        "title": report.title,
        "summary": report.summary,
        "sections": [{"heading": s.heading, "content": s.content} for s in report.sections],
    }

    # Load theme if provided
    theme_spec = {}
    if body.theme_id:
        result = await db.execute(
            select(BrandThemeModel).where(
                BrandThemeModel.id == body.theme_id,
                BrandThemeModel.user_id == current_user.id,
            )
        )
        theme = result.scalar_one_or_none()
        if theme:
            theme_spec = {
                "brand_name": theme.name,
                "colors": {
                    "primary": theme.primary_color,
                    "secondary": theme.secondary_color,
                    "accent": theme.accent_color,
                    "background": theme.background_color,
                    "text": theme.text_color,
                },
                "typography": {"heading": theme.font_heading, "body": theme.font_body},
                "ppt": {"slide_layout": theme.slide_layout, "slide_transition": theme.slide_transition},
                "video": {
                    "lower_third_style": theme.lower_third_style,
                    "intro_path": theme.video_intro_path,
                    "outro_path": theme.video_outro_path,
                    "bg_music_path": theme.video_bg_music_path,
                    "resolution": "1920x1080",
                    "fps": 30,
                },
                "audio": {
                    "tts_voice": theme.tts_voice,
                    "intro_path": theme.podcast_intro_path,
                    "outro_path": theme.podcast_outro_path,
                    "bg_music_path": theme.podcast_bg_music_path,
                    "speaking_rate": 1.0,
                },
            }

    from agents.video_agent import VideoAgent
    agent = VideoAgent(llm, redis)
    state = {
        "report_data": report_data,
        "theme_spec": theme_spec,
        "video_type": body.video_type,
        "duration_min": body.duration_min,
        "tone": body.tone,
        "target_platform": body.target_platform,
    }
    result = await agent.execute(state)
    production = result["video_production"]

    # Save as content piece
    content = ContentPieceModel(
        research_task_id=body.research_task_id,
        user_id=current_user.id,
        title=production.get("title", report.title),
        content=production.get("description", ""),
        format=f"video_{body.video_type}",
        tone=body.tone,
        status="draft",
    )
    db.add(content)
    await db.flush()

    return {
        "content_id": str(content.id),
        "production": production,
        "scene_count": len(production.get("scenes", [])),
        "platform": body.target_platform,
    }


@router.post("/script", status_code=201)
async def generate_video_script(
    body: GenerateScriptRequest,
    db: AsyncSession = Depends(get_db_session),
    llm=Depends(get_llm_provider),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    """Generate a YouTube-style video script with timestamps and B-roll notes."""
    repo = PostgresTaskRepository(db)
    report = await repo.get_report(body.research_task_id)
    if not report:
        raise HTTPException(status_code=404, detail="Research report not found")

    report_data = {
        "title": report.title,
        "summary": report.summary,
        "sections": [{"heading": s.heading, "content": s.content} for s in report.sections],
    }

    from agents.video_script import VideoScriptAgent
    agent = VideoScriptAgent(llm, redis)
    state = {
        "report_data": report_data,
        "video_length": body.video_length,
        "tone": body.tone,
    }
    result = await agent.execute(state)
    script = result.get("video_script", "")

    content = ContentPieceModel(
        research_task_id=body.research_task_id,
        user_id=current_user.id,
        title=f"Video Script: {report.title}",
        content=script,
        format="video_script",
        tone=body.tone,
        status="draft",
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)

    return {
        "content_id": str(content.id),
        "title": content.title,
        "script": script,
    }


@router.get("/assets/{content_id}")
async def list_video_assets(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List video assets for a content piece."""
    result = await db.execute(
        select(VideoAssetModel).where(VideoAssetModel.content_id == content_id)
    )
    assets = result.scalars().all()
    return {
        "assets": [
            {
                "id": str(a.id),
                "type": a.type,
                "file_path": a.file_path,
                "duration_seconds": a.duration_seconds,
                "resolution": a.resolution,
                "created_at": a.created_at,
            }
            for a in assets
        ]
    }
