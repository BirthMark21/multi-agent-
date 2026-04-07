"""
Brand Theme Service
Manages brand theme CRUD and orchestrates themed production
(PPT, video, podcast/audio) by wiring ThemeAgent → production services.
"""
import uuid
from pathlib import Path
from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.db.models import (
    BrandThemeModel, ContentPieceModel,
    AudioAssetModel, VideoAssetModel,
)
from core.interfaces.llm_provider import LLMProvider
from infrastructure.cache.redis_client import RedisClient

logger = structlog.get_logger()


class BrandThemeService:

    def __init__(self, db: AsyncSession, llm: LLMProvider, redis: RedisClient):
        self.db    = db
        self.llm   = llm
        self.redis = redis

    # ------------------------------------------------------------------ CRUD
    async def create_theme(self, user_id: UUID, data: dict) -> BrandThemeModel:
        theme = BrandThemeModel(id=uuid.uuid4(), user_id=user_id, **data)
        self.db.add(theme)
        await self.db.commit()
        await self.db.refresh(theme)
        logger.info("brand_theme_created", id=str(theme.id), name=theme.name)
        return theme

    async def list_themes(self, user_id: UUID) -> list:
        result = await self.db.execute(
            select(BrandThemeModel).where(BrandThemeModel.user_id == user_id)
            .order_by(BrandThemeModel.created_at.desc())
        )
        return result.scalars().all()

    async def get_theme(self, theme_id: UUID, user_id: UUID) -> Optional[BrandThemeModel]:
        result = await self.db.execute(
            select(BrandThemeModel).where(
                BrandThemeModel.id == theme_id,
                BrandThemeModel.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def update_theme(self, theme_id: UUID, user_id: UUID, data: dict) -> BrandThemeModel:
        theme = await self.get_theme(theme_id, user_id)
        if not theme:
            raise ValueError("Theme not found")
        for k, v in data.items():
            if hasattr(theme, k) and v is not None:
                setattr(theme, k, v)
        await self.db.commit()
        await self.db.refresh(theme)
        return theme

    async def delete_theme(self, theme_id: UUID, user_id: UUID) -> None:
        theme = await self.get_theme(theme_id, user_id)
        if theme:
            await self.db.delete(theme)
            await self.db.commit()

    async def set_active(self, theme_id: UUID, user_id: UUID) -> None:
        themes = await self.list_themes(user_id)
        for t in themes:
            t.active = (t.id == theme_id)
        await self.db.commit()

    async def get_active_theme(self, user_id: UUID) -> Optional[BrandThemeModel]:
        result = await self.db.execute(
            select(BrandThemeModel).where(
                BrandThemeModel.user_id == user_id,
                BrandThemeModel.active == True,
            )
        )
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------ PRODUCTION
    async def produce_themed_ppt(
        self,
        content_id: UUID,
        user_id: UUID,
        theme_id: Optional[UUID] = None,
        slide_count: int = 15,
    ) -> dict:
        """Generate a fully branded PPTX from a content piece."""
        content, theme = await self._get_content_and_theme(content_id, user_id, theme_id)

        from agents.presentation import PresentationAgent
        from agents.theme_agent import ThemeAgent

        # 1. Generate presentation outline
        pres_agent = PresentationAgent(self.llm, self.redis)
        state = {
            "report_data": {"title": content.title, "summary": content.content[:500], "sections": []},
            "slide_count": slide_count,
            "tone": content.tone or "professional",
        }
        state = await pres_agent.execute(state)

        # 2. Apply brand theme
        theme_agent = ThemeAgent(self.llm, self.redis)
        state["theme"]  = _theme_to_dict(theme)
        state["target"] = "ppt"
        state = await theme_agent.execute(state)

        pptx_path = state.get("themed_pptx_path", "")
        logger.info("themed_ppt_produced", content_id=str(content_id), path=pptx_path)
        return {
            "file_path": pptx_path,
            "slide_count": state.get("slide_count", slide_count),
            "theme_name": theme.name if theme else "default",
        }

    async def produce_themed_video(
        self,
        content_id: UUID,
        user_id: UUID,
        theme_id: Optional[UUID] = None,
        with_narration: bool = True,
        resolution: str = "1920x1080",
    ) -> dict:
        """Generate a branded video from a content piece."""
        content, theme = await self._get_content_and_theme(content_id, user_id, theme_id)

        from agents.video_script import VideoScriptAgent
        from agents.theme_agent import ThemeAgent
        from services.audio_service import AudioService
        from services.video_production_service import VideoProductionService

        # 1. Generate video script if not already a video_script format
        if content.format != "video_script":
            script_agent = VideoScriptAgent(self.llm, self.redis)
            script_state = await script_agent.execute({
                "report_data": {"title": content.title, "summary": content.content[:500], "sections": []},
                "tone": content.tone or "professional",
                "video_length": 5,
            })
            video_script = script_state.get("video_script", content.content)
        else:
            video_script = content.content

        # 2. Apply video theme → get video_spec
        theme_agent = ThemeAgent(self.llm, self.redis)
        theme_state = await theme_agent.execute({
            "theme": _theme_to_dict(theme),
            "target": "video",
            "video_script": video_script,
            "report_data": {"title": content.title, "summary": ""},
            "resolution": resolution,
        })
        video_spec = theme_state.get("video_spec", {})

        # 3. TTS narration
        audio_path = None
        if with_narration:
            audio_svc = AudioService()
            audio_result = await audio_svc.produce_tts_audio(
                script=video_script,
                voice=theme.tts_voice if theme else None,
                content_id=str(content_id),
            )
            audio_path = audio_result.get("file_path")

        # 4. Produce video
        video_svc = VideoProductionService()
        video_path = await video_svc.produce_slideshow_video(video_spec, audio_path)

        # 5. Persist VideoAsset
        asset = VideoAssetModel(
            content_id=content_id,
            type="slideshow",
            file_path=video_path,
            resolution=resolution,
            brand_theme_id=theme.id if theme else None,
            script=video_script,
        )
        self.db.add(asset)
        await self.db.commit()
        await self.db.refresh(asset)

        return {
            "id": str(asset.id),
            "file_path": video_path,
            "type": "slideshow",
            "theme_name": theme.name if theme else "default",
        }

    async def produce_podcast(
        self,
        content_id: UUID,
        user_id: UUID,
        theme_id: Optional[UUID] = None,
        podcast_format: str = "solo",
        duration_minutes: int = 20,
        show_name: str = "The Research Podcast",
    ) -> dict:
        """Generate a branded podcast episode from a content piece."""
        content, theme = await self._get_content_and_theme(content_id, user_id, theme_id)

        from agents.podcast_script import PodcastScriptAgent
        from agents.theme_agent import ThemeAgent
        from services.audio_service import AudioService

        # 1. Generate podcast script
        pod_agent = PodcastScriptAgent(self.llm, self.redis)
        pod_state = await pod_agent.execute({
            "report_data": {"title": content.title, "summary": content.content[:800], "sections": []},
            "podcast_format": podcast_format,
            "duration_minutes": duration_minutes,
            "show_name": show_name,
            "tone": content.tone or "conversational",
        })
        podcast_script = pod_state.get("podcast_script", content.content)

        # 2. Apply audio theme → get audio_spec
        theme_agent = ThemeAgent(self.llm, self.redis)
        theme_state = await theme_agent.execute({
            "theme": _theme_to_dict(theme),
            "target": "podcast",
            "audio_script": podcast_script,
            "report_data": {"title": content.title, "summary": ""},
        })
        audio_spec = theme_state.get("audio_spec", {})
        audio_spec["script"] = podcast_script

        # 3. Produce podcast audio
        audio_svc = AudioService()
        audio_result = await audio_svc.produce_podcast(audio_spec, str(content_id))

        # 4. Persist AudioAsset
        asset = AudioAssetModel(
            content_id=content_id,
            type="podcast",
            file_path=audio_result.get("file_path", ""),
            duration_seconds=audio_result.get("duration_seconds", 0),
            voice_id=audio_spec.get("voice"),
            brand_theme_id=theme.id if theme else None,
            script=podcast_script,
        )
        self.db.add(asset)
        await self.db.commit()
        await self.db.refresh(asset)

        return {
            "id": str(asset.id),
            "file_path": audio_result.get("file_path", ""),
            "duration_seconds": audio_result.get("duration_seconds", 0),
            "podcast_script": podcast_script,
            "theme_name": theme.name if theme else "default",
        }

    async def produce_tts_audio(
        self,
        content_id: UUID,
        user_id: UUID,
        theme_id: Optional[UUID] = None,
    ) -> dict:
        """Generate TTS read-aloud audio for any content piece."""
        content, theme = await self._get_content_and_theme(content_id, user_id, theme_id)

        from services.audio_service import AudioService
        audio_svc = AudioService()
        voice = theme.tts_voice if theme else None
        result = await audio_svc.produce_tts_audio(
            script=content.content,
            voice=voice,
            content_id=str(content_id),
        )

        asset = AudioAssetModel(
            content_id=content_id,
            type="tts",
            file_path=result.get("file_path", ""),
            duration_seconds=result.get("duration_seconds", 0),
            voice_id=result.get("voice"),
            brand_theme_id=theme.id if theme else None,
            script=content.content[:500],
        )
        self.db.add(asset)
        await self.db.commit()
        await self.db.refresh(asset)

        return {
            "id": str(asset.id),
            "file_path": result.get("file_path", ""),
            "duration_seconds": result.get("duration_seconds", 0),
        }

    # ------------------------------------------------------------------ helpers
    async def _get_content_and_theme(
        self,
        content_id: UUID,
        user_id: UUID,
        theme_id: Optional[UUID],
    ):
        result = await self.db.execute(
            select(ContentPieceModel).where(
                ContentPieceModel.id == content_id,
                ContentPieceModel.user_id == user_id,
            )
        )
        content = result.scalar_one_or_none()
        if not content:
            raise ValueError("Content not found")

        if theme_id:
            theme = await self.get_theme(theme_id, user_id)
        else:
            theme = await self.get_active_theme(user_id)

        return content, theme


def _theme_to_dict(theme: Optional[BrandThemeModel]) -> dict:
    if not theme:
        return {}
    return {
        "primary_color":      theme.primary_color,
        "secondary_color":    theme.secondary_color,
        "accent_color":       theme.accent_color,
        "background_color":   theme.background_color,
        "text_color":         theme.text_color,
        "font_heading":       theme.font_heading,
        "font_body":          theme.font_body,
        "logo_path":          theme.logo_path,
        "slide_layout":       theme.slide_layout,
        "slide_transition":   theme.slide_transition,
        "video_intro_path":   theme.video_intro_path,
        "video_outro_path":   theme.video_outro_path,
        "video_bg_music_path": theme.video_bg_music_path,
        "lower_third_style":  theme.lower_third_style,
        "tts_voice":          theme.tts_voice,
        "podcast_intro_path": theme.podcast_intro_path,
        "podcast_outro_path": theme.podcast_outro_path,
        "podcast_bg_music_path": theme.podcast_bg_music_path,
    }
