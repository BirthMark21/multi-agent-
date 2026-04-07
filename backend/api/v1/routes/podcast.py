"""
Podcast / Audio production routes.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user, get_llm_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentPieceModel, BrandThemeModel, AudioAssetModel
from infrastructure.cache.redis_client import get_redis
from infrastructure.db.postgres_repository import PostgresTaskRepository

router = APIRouter(prefix="/podcast", tags=["podcast"])


class GenerateEpisodeRequest(BaseModel):
    research_task_id: UUID
    episode_format: str = "solo"        # solo | interview | panel | narrative
    duration_min: int = 20
    tone: str = "conversational"
    host_name: str = "Host"
    guest_name: Optional[str] = "Guest"
    podcast_name: Optional[str] = None
    theme_id: Optional[UUID] = None


class GenerateScriptRequest(BaseModel):
    research_task_id: UUID
    podcast_format: str = "solo"
    duration_minutes: int = 20
    tone: str = "conversational"
    show_name: str = "The Research Podcast"
    episode_number: int = 1
    theme_id: Optional[UUID] = None


def _load_theme_spec(theme: BrandThemeModel) -> dict:
    return {
        "brand_name": theme.name,
        "audio": {
            "tts_voice": theme.tts_voice or "en-US-Neural2-D",
            "intro_path": theme.podcast_intro_path,
            "outro_path": theme.podcast_outro_path,
            "bg_music_path": theme.podcast_bg_music_path,
            "speaking_rate": 1.0,
        },
    }


@router.post("/episode", status_code=201)
async def generate_episode(
    body: GenerateEpisodeRequest,
    db: AsyncSession = Depends(get_db_session),
    llm=Depends(get_llm_provider),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    """Generate a complete podcast episode package (script, show notes, chapters, SRT)."""
    repo = PostgresTaskRepository(db)
    report = await repo.get_report(body.research_task_id)
    if not report:
        raise HTTPException(status_code=404, detail="Research report not found")

    report_data = {
        "title": report.title,
        "summary": report.summary,
        "sections": [{"heading": s.heading, "content": s.content} for s in report.sections],
    }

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
            theme_spec = _load_theme_spec(theme)

    from agents.podcast_agent import PodcastAgent
    agent = PodcastAgent(llm, redis)
    state = {
        "report_data": report_data,
        "theme_spec": theme_spec,
        "episode_format": body.episode_format,
        "duration_min": body.duration_min,
        "tone": body.tone,
        "host_name": body.host_name,
        "guest_name": body.guest_name,
        "podcast_name": body.podcast_name or theme_spec.get("brand_name", "The Podcast"),
    }
    result = await agent.execute(state)
    episode = result["podcast_episode"]

    # Flatten transcript as the content body
    transcript = episode.get("transcript", "")
    content = ContentPieceModel(
        research_task_id=body.research_task_id,
        user_id=current_user.id,
        title=episode.get("episode_title", f"Podcast: {report.title}"),
        content=transcript,
        format="podcast",
        tone=body.tone,
        status="draft",
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)

    return {
        "content_id": str(content.id),
        "episode": episode,
        "chapter_count": len(episode.get("chapters", [])),
    }


@router.post("/script", status_code=201)
async def generate_podcast_script(
    body: GenerateScriptRequest,
    db: AsyncSession = Depends(get_db_session),
    llm=Depends(get_llm_provider),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    """Generate a podcast script (simpler, script-only output)."""
    repo = PostgresTaskRepository(db)
    report = await repo.get_report(body.research_task_id)
    if not report:
        raise HTTPException(status_code=404, detail="Research report not found")

    report_data = {
        "title": report.title,
        "summary": report.summary,
        "sections": [{"heading": s.heading, "content": s.content} for s in report.sections],
    }

    from agents.podcast_script import PodcastScriptAgent
    agent = PodcastScriptAgent(llm, redis)
    state = {
        "report_data": report_data,
        "podcast_format": body.podcast_format,
        "duration_minutes": body.duration_minutes,
        "tone": body.tone,
        "show_name": body.show_name,
        "episode_number": body.episode_number,
    }
    result = await agent.execute(state)
    script = result.get("podcast_script", "")

    content = ContentPieceModel(
        research_task_id=body.research_task_id,
        user_id=current_user.id,
        title=f"Podcast Script: {report.title}",
        content=script,
        format="podcast",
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
        "estimated_duration_minutes": body.duration_minutes,
    }


@router.get("/assets/{content_id}")
async def list_audio_assets(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List audio assets for a content piece."""
    result = await db.execute(
        select(AudioAssetModel).where(AudioAssetModel.content_id == content_id)
    )
    assets = result.scalars().all()
    return {
        "assets": [
            {
                "id": str(a.id),
                "type": a.type,
                "file_path": a.file_path,
                "duration_seconds": a.duration_seconds,
                "voice_id": a.voice_id,
                "created_at": a.created_at,
            }
            for a in assets
        ]
    }
