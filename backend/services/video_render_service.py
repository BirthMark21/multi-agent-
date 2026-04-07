"""
Video Render Service — assembles a video from a production manifest.
Uses ffmpeg for assembly. Supports slideshow, explainer, and short-form.
"""
import uuid
import asyncio
import json
import subprocess
from pathlib import Path
from typing import Optional

import structlog

logger = structlog.get_logger()


class VideoRenderService:
    def __init__(self, output_dir: Optional[str] = None, media_dir: Optional[str] = None):
        self.output_dir = Path(output_dir or "/app/exports/video")
        self.media_dir  = Path(media_dir  or "/app/media")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def render_slideshow(
        self,
        production: dict,
        theme_spec: dict,
        slide_image_paths: list[str],
    ) -> str:
        """
        Render a slideshow video from slide images + voiceover audio.
        Each scene gets its corresponding slide image.
        """
        scenes   = production.get("scenes", [])
        manifest = production.get("assembly_manifest", {})
        fps      = manifest.get("fps", 30)
        res      = manifest.get("resolution", "1920x1080")

        if not slide_image_paths:
            logger.warning("no_slide_images_provided")
            return ""

        output_path = str(self.output_dir / f"video_{uuid.uuid4()}.mp4")

        # Build ffmpeg input list: each image shown for scene duration
        inputs = []
        for i, scene in enumerate(scenes):
            img_path = slide_image_paths[i] if i < len(slide_image_paths) else slide_image_paths[-1]
            duration = scene.get("duration", 5)
            inputs.extend(["-loop", "1", "-t", str(duration), "-i", img_path])

        if not inputs:
            return ""

        # Concat filter
        n = len(scenes)
        filter_parts = "".join(f"[{i}:v]" for i in range(n))
        filter_str   = f"{filter_parts}concat=n={n}:v=1:a=0[v]"

        cmd = [
            "ffmpeg", "-y",
            *inputs,
            "-filter_complex", filter_str,
            "-map", "[v]",
            "-vf", f"scale={res.replace('x', ':')}",
            "-r", str(fps),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            output_path,
        ]

        success = await asyncio.get_event_loop().run_in_executor(
            None, self._run_ffmpeg, cmd
        )

        if success:
            logger.info("slideshow_rendered", path=output_path)
            return output_path
        return ""

    async def add_audio_to_video(self, video_path: str, audio_path: str) -> str:
        """Mux audio into a video file."""
        output_path = video_path.replace(".mp4", "_with_audio.mp4")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            output_path,
        ]
        success = await asyncio.get_event_loop().run_in_executor(
            None, self._run_ffmpeg, cmd
        )
        return output_path if success else video_path

    async def add_captions(self, video_path: str, srt_content: str) -> str:
        """Burn captions into video using ffmpeg subtitles filter."""
        if not srt_content:
            return video_path

        srt_path = self.output_dir / f"captions_{uuid.uuid4()}.srt"
        srt_path.write_text(srt_content)

        output_path = video_path.replace(".mp4", "_captioned.mp4")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", f"subtitles={srt_path}",
            "-c:a", "copy",
            output_path,
        ]
        success = await asyncio.get_event_loop().run_in_executor(
            None, self._run_ffmpeg, cmd
        )
        return output_path if success else video_path

    async def add_lower_third(
        self,
        video_path: str,
        text: str,
        style: str = "minimal",
        start_sec: float = 1.0,
        duration_sec: float = 4.0,
        brand_color: str = "#4F46E5",
    ) -> str:
        """Overlay a branded lower-third text graphic."""
        color_hex = brand_color.lstrip("#")
        output_path = video_path.replace(".mp4", "_lt.mp4")

        # drawtext filter for lower third
        drawtext = (
            f"drawtext=text='{text}'"
            f":fontsize=28:fontcolor=white"
            f":x=60:y=h-80"
            f":enable='between(t,{start_sec},{start_sec + duration_sec})'"
            f":box=1:boxcolor=0x{color_hex}@0.8:boxborderw=10"
        )

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", drawtext,
            "-c:a", "copy",
            output_path,
        ]
        success = await asyncio.get_event_loop().run_in_executor(
            None, self._run_ffmpeg, cmd
        )
        return output_path if success else video_path

    async def add_intro_outro(
        self,
        video_path: str,
        intro_path: Optional[str],
        outro_path: Optional[str],
    ) -> str:
        """Prepend intro and append outro to video."""
        parts = []
        if intro_path and Path(intro_path).exists():
            parts.append(intro_path)
        parts.append(video_path)
        if outro_path and Path(outro_path).exists():
            parts.append(outro_path)

        if len(parts) == 1:
            return video_path

        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            for p in parts:
                f.write(f"file '{p}'\n")
            concat_list = f.name

        output_path = video_path.replace(".mp4", "_final.mp4")
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", concat_list,
            "-c", "copy",
            output_path,
        ]
        success = await asyncio.get_event_loop().run_in_executor(
            None, self._run_ffmpeg, cmd
        )
        return output_path if success else video_path

    @staticmethod
    def _run_ffmpeg(cmd: list) -> bool:
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=300)
            if result.returncode != 0:
                logger.error("ffmpeg_error", stderr=result.stderr.decode()[:500])
                return False
            return True
        except Exception as e:
            logger.error("ffmpeg_exception", error=str(e))
            return False
