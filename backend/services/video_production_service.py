"""
Video Production Service
Assembles branded videos from:
  - video_spec (from ThemeAgent)
  - TTS audio (from AudioService)
  - Generated images (from ImageGeneratorService)
  - Brand assets (intro/outro/music from BrandTheme)

Uses MoviePy + FFmpeg (100% open source).
"""
import uuid
import json
import structlog
from pathlib import Path
from typing import Optional

from config.settings import settings

logger = structlog.get_logger()


class VideoProductionService:

    def __init__(self):
        self.video_dir = Path(settings.VIDEO_STORAGE_PATH)
        self.audio_dir = Path(settings.AUDIO_STORAGE_PATH)
        self.video_dir.mkdir(parents=True, exist_ok=True)
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    async def produce_slideshow_video(
        self,
        video_spec: dict,
        audio_path: Optional[str] = None,
    ) -> str:
        """
        Create a branded slideshow video from video_spec + optional narration audio.
        Each segment becomes a slide card with branded colors and text overlay.
        """
        try:
            from moviepy.editor import (
                ImageClip, AudioFileClip, CompositeVideoClip,
                concatenate_videoclips, TextClip, ColorClip,
            )
            import numpy as np
        except ImportError:
            logger.warning("moviepy_not_installed", msg="Install moviepy for video production")
            return await self._produce_ffmpeg_slideshow(video_spec, audio_path)

        theme   = video_spec.get("theme", {})
        segments = video_spec.get("segments", [])
        title   = video_spec.get("title", "Video")
        res_str = video_spec.get("resolution", "1920x1080")
        w, h    = map(int, res_str.split("x"))
        fps     = video_spec.get("fps", 30)

        bg_rgb  = _hex_to_rgb_tuple(theme.get("background_color", "#111827"))
        txt_rgb = _hex_to_rgb_tuple(theme.get("text_color",       "#FFFFFF"))
        acc_rgb = _hex_to_rgb_tuple(theme.get("accent_color",     "#06B6D4"))
        pri_rgb = _hex_to_rgb_tuple(theme.get("primary_color",    "#4F46E5"))
        font    = theme.get("font_heading", "DejaVu-Sans")

        clips = []

        # Title card
        title_clip = self._make_title_card(title, w, h, pri_rgb, txt_rgb, font, duration=4)
        clips.append(title_clip)

        # Segment cards
        for seg in segments:
            duration = float(seg.get("duration_seconds", 8))
            text     = seg.get("text", "")[:200]
            lower    = seg.get("lower_third", "")

            bg_clip  = ColorClip(size=(w, h), color=bg_rgb, duration=duration)

            # Accent bar at bottom
            bar = ColorClip(size=(w, 6), color=acc_rgb, duration=duration)
            bar = bar.set_position(("center", h - 6))

            # Main text
            try:
                txt_clip = (
                    TextClip(text, fontsize=42, color=_rgb_to_hex(txt_rgb),
                             font=font, method="caption", size=(w - 160, None))
                    .set_duration(duration)
                    .set_position(("center", "center"))
                )
                card = CompositeVideoClip([bg_clip, bar, txt_clip])
            except Exception:
                card = bg_clip

            # Lower third
            if lower:
                try:
                    lt = (
                        TextClip(lower, fontsize=24, color=_rgb_to_hex(acc_rgb),
                                 font=font, method="label")
                        .set_duration(duration)
                        .set_position((80, h - 80))
                    )
                    card = CompositeVideoClip([card, lt])
                except Exception:
                    pass

            clips.append(card)

        # End card
        end_clip = self._make_title_card("Thank You", w, h, pri_rgb, txt_rgb, font, duration=3)
        clips.append(end_clip)

        final = concatenate_videoclips(clips, method="compose")

        # Attach narration audio
        if audio_path and Path(audio_path).exists():
            try:
                narration = AudioFileClip(audio_path)
                # Trim or loop to match video length
                if narration.duration < final.duration:
                    from moviepy.editor import afx
                    narration = afx.audio_loop(narration, duration=final.duration)
                else:
                    narration = narration.subclip(0, final.duration)
                final = final.set_audio(narration)
            except Exception as e:
                logger.warning("audio_attach_failed", error=str(e))

        # Background music (low volume)
        bg_music = theme.get("bg_music_path")
        if bg_music and Path(bg_music).exists():
            try:
                from moviepy.editor import CompositeAudioClip, afx
                music = AudioFileClip(bg_music).volumex(0.08)
                if music.duration < final.duration:
                    music = afx.audio_loop(music, duration=final.duration)
                else:
                    music = music.subclip(0, final.duration)
                if final.audio:
                    final = final.set_audio(CompositeAudioClip([final.audio, music]))
                else:
                    final = final.set_audio(music)
            except Exception as e:
                logger.warning("bg_music_failed", error=str(e))

        out_path = self.video_dir / f"video_{uuid.uuid4()}.mp4"
        final.write_videofile(
            str(out_path), fps=fps, codec="libx264",
            audio_codec="aac", logger=None,
        )
        logger.info("video_produced", path=str(out_path))
        return str(out_path)

    async def _produce_ffmpeg_slideshow(
        self,
        video_spec: dict,
        audio_path: Optional[str] = None,
    ) -> str:
        """Fallback: pure FFmpeg lavfi text slides when MoviePy is unavailable."""
        import asyncio
        import shlex

        theme    = video_spec.get("theme", {})
        segments = video_spec.get("segments", [])
        title    = video_spec.get("title", "Video")
        bg_color = theme.get("background_color", "#111827").lstrip("#")
        txt_color = theme.get("text_color", "#FFFFFF").lstrip("#")
        res      = video_spec.get("resolution", "1920x1080")
        fps      = video_spec.get("fps", 30)

        # Build concat list of lavfi color clips with drawtext
        filter_parts = []
        total_duration = 0

        all_segments = [{"text": title, "duration_seconds": 4}] + segments
        for seg in all_segments:
            dur  = float(seg.get("duration_seconds", 6))
            text = seg.get("text", "")[:80].replace("'", "\\'").replace(":", "\\:")
            filter_parts.append(
                f"color=c=0x{bg_color}:size={res}:duration={dur}:rate={fps},"
                f"drawtext=text='{text}':fontcolor=0x{txt_color}:fontsize=40:"
                f"x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=10"
            )
            total_duration += dur

        out_path = self.video_dir / f"video_{uuid.uuid4()}.mp4"

        # Concat via xstack is complex; use simple loop approach
        cmd_parts = [settings.FFMPEG_PATH, "-y"]
        for i, fp in enumerate(filter_parts):
            cmd_parts += ["-f", "lavfi", "-i", fp]

        inputs = len(filter_parts)
        concat_filter = f"{''.join(f'[{i}:v]' for i in range(inputs))}concat=n={inputs}:v=1:a=0[outv]"
        cmd_parts += ["-filter_complex", concat_filter, "-map", "[outv]"]

        if audio_path and Path(audio_path).exists():
            cmd_parts += ["-i", audio_path, "-map", f"{inputs}:a", "-shortest"]

        cmd_parts += ["-c:v", "libx264", "-preset", "fast", str(out_path)]

        proc = await asyncio.create_subprocess_exec(
            *cmd_parts,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode != 0:
            logger.error("ffmpeg_failed", stderr=stderr.decode()[:500])
            raise RuntimeError("FFmpeg video production failed")

        logger.info("ffmpeg_video_produced", path=str(out_path))
        return str(out_path)

    def _make_title_card(self, text, w, h, bg_rgb, txt_rgb, font, duration=4):
        try:
            from moviepy.editor import ColorClip, TextClip, CompositeVideoClip
            bg   = ColorClip(size=(w, h), color=bg_rgb, duration=duration)
            txt  = (
                TextClip(text, fontsize=60, color=_rgb_to_hex(txt_rgb),
                         font=font, method="caption", size=(w - 200, None))
                .set_duration(duration)
                .set_position("center")
            )
            return CompositeVideoClip([bg, txt])
        except Exception:
            from moviepy.editor import ColorClip
            return ColorClip(size=(w, h), color=bg_rgb, duration=duration)


def _hex_to_rgb_tuple(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb: tuple) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)
