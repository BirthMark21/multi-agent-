"""
Audio Service
Handles:
  - TTS synthesis via Coqui TTS (open source, self-hosted)
  - Podcast episode assembly (intro + narration + outro + bg music)
  - Audio export (MP3, WAV, OGG)

Coqui TTS server: https://github.com/coqui-ai/TTS
Run with: docker run -p 5002:5002 ghcr.io/coqui-ai/tts
"""
import uuid
import asyncio
import structlog
import httpx
from pathlib import Path
from typing import Optional

from config.settings import settings

logger = structlog.get_logger()


class AudioService:

    def __init__(self):
        self.tts_url   = settings.TTS_ENGINE_URL
        self.audio_dir = Path(settings.AUDIO_STORAGE_PATH)
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ TTS
    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
        output_format: str = "wav",
    ) -> str:
        """Convert text to speech via Coqui TTS REST API."""
        voice = voice or settings.TTS_DEFAULT_VOICE
        out_path = self.audio_dir / f"tts_{uuid.uuid4()}.{output_format}"

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.get(
                    f"{self.tts_url}/api/tts",
                    params={
                        "text": text[:5000],
                        "speaker_id": settings.TTS_SPEAKER_ID or "",
                        "style_wav": "",
                    },
                )
                if response.status_code == 200:
                    out_path.write_bytes(response.content)
                    logger.info("tts_synthesized", chars=len(text), path=str(out_path))
                    return str(out_path)
                else:
                    logger.error("tts_failed", status=response.status_code)
                    return await self._fallback_tts(text, str(out_path))
        except Exception as e:
            logger.error("tts_error", error=str(e))
            return await self._fallback_tts(text, str(out_path))

    async def _fallback_tts(self, text: str, out_path: str) -> str:
        """Fallback: pyttsx3 offline TTS (no GPU needed)."""
        try:
            import pyttsx3
            import threading

            def _synth():
                engine = pyttsx3.init()
                engine.setProperty("rate", 160)
                engine.save_to_file(text[:5000], out_path)
                engine.runAndWait()

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, _synth)
            logger.info("fallback_tts_used", path=out_path)
            return out_path
        except Exception as e:
            logger.error("fallback_tts_failed", error=str(e))
            # Return empty path — caller handles gracefully
            return ""

    # ------------------------------------------------------------------ PODCAST
    async def produce_podcast(
        self,
        audio_spec: dict,
        content_id: str,
    ) -> dict:
        """
        Assemble a full podcast episode:
          [branded_intro] + [host_intro_tts] + [main_narration_tts] + [outro_tts] + [branded_outro]
        with optional background music mixed at low volume.
        """
        voice       = audio_spec.get("voice", settings.TTS_DEFAULT_VOICE)
        script      = audio_spec.get("script", "")
        intro_text  = audio_spec.get("intro_text", "")
        outro_text  = audio_spec.get("outro_text", "")
        bg_music    = audio_spec.get("bg_music_path")
        intro_audio = audio_spec.get("intro_audio_path")
        outro_audio = audio_spec.get("outro_audio_path")
        bg_vol      = float(audio_spec.get("bg_music_volume", 0.08))

        segments = []

        # 1. Branded intro jingle
        if intro_audio and Path(intro_audio).exists():
            segments.append(("file", intro_audio))

        # 2. Host intro TTS
        if intro_text:
            path = await self.synthesize(intro_text, voice)
            if path:
                segments.append(("file", path))

        # 3. Main narration — split into chunks to avoid TTS limits
        for chunk in _split_text(script, max_chars=2000):
            path = await self.synthesize(chunk, voice)
            if path:
                segments.append(("file", path))

        # 4. Outro TTS
        if outro_text:
            path = await self.synthesize(outro_text, voice)
            if path:
                segments.append(("file", path))

        # 5. Branded outro jingle
        if outro_audio and Path(outro_audio).exists():
            segments.append(("file", outro_audio))

        # Concatenate all segments
        out_path = await self._concat_audio(segments, content_id)

        # Mix background music
        if bg_music and Path(bg_music).exists() and out_path:
            out_path = await self._mix_bg_music(out_path, bg_music, bg_vol)

        # Get duration
        duration = await self._get_duration(out_path) if out_path else 0.0

        return {
            "file_path": out_path,
            "duration_seconds": duration,
            "voice": voice,
            "segments_count": len(segments),
        }

    async def produce_tts_audio(
        self,
        script: str,
        voice: Optional[str] = None,
        content_id: str = "",
    ) -> dict:
        """Simple TTS for blog/article read-aloud."""
        voice = voice or settings.TTS_DEFAULT_VOICE
        segments = []

        for chunk in _split_text(script, max_chars=2000):
            path = await self.synthesize(chunk, voice)
            if path:
                segments.append(("file", path))

        out_path = await self._concat_audio(segments, content_id or str(uuid.uuid4()))
        duration = await self._get_duration(out_path) if out_path else 0.0

        return {
            "file_path": out_path,
            "duration_seconds": duration,
            "voice": voice,
        }

    # ------------------------------------------------------------------ FFmpeg helpers
    async def _concat_audio(self, segments: list, content_id: str) -> str:
        """Concatenate audio files using FFmpeg."""
        if not segments:
            return ""

        file_paths = [s[1] for s in segments if Path(s[1]).exists()]
        if not file_paths:
            return ""

        if len(file_paths) == 1:
            return file_paths[0]

        # Write concat list
        list_path = self.audio_dir / f"concat_{uuid.uuid4()}.txt"
        list_path.write_text("\n".join(f"file '{p}'" for p in file_paths))

        out_path = self.audio_dir / f"podcast_{content_id}_{uuid.uuid4()}.mp3"

        proc = await asyncio.create_subprocess_exec(
            settings.FFMPEG_PATH, "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(list_path),
            "-c:a", "libmp3lame", "-q:a", "2",
            str(out_path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        list_path.unlink(missing_ok=True)

        if proc.returncode != 0:
            logger.error("ffmpeg_concat_failed", stderr=stderr.decode()[:300])
            return file_paths[0]  # return first segment as fallback

        return str(out_path)

    async def _mix_bg_music(self, speech_path: str, music_path: str, volume: float) -> str:
        """Mix background music under speech using FFmpeg amix."""
        out_path = self.audio_dir / f"mixed_{uuid.uuid4()}.mp3"

        proc = await asyncio.create_subprocess_exec(
            settings.FFMPEG_PATH, "-y",
            "-i", speech_path,
            "-i", music_path,
            "-filter_complex",
            f"[1:a]volume={volume},aloop=loop=-1:size=2e+09[bg];[0:a][bg]amix=inputs=2:duration=first[out]",
            "-map", "[out]",
            "-c:a", "libmp3lame", "-q:a", "2",
            str(out_path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()

        if proc.returncode != 0:
            logger.error("ffmpeg_mix_failed", stderr=stderr.decode()[:300])
            return speech_path

        return str(out_path)

    async def _get_duration(self, file_path: str) -> float:
        """Get audio duration in seconds via FFprobe."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "ffprobe", "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "csv=p=0",
                file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await proc.communicate()
            return float(stdout.decode().strip())
        except Exception:
            return 0.0


# ------------------------------------------------------------------ helpers

def _split_text(text: str, max_chars: int = 2000) -> list:
    """Split text into chunks at sentence boundaries."""
    import re
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks, current = [], ""
    for sentence in sentences:
        if len(current) + len(sentence) > max_chars and current:
            chunks.append(current.strip())
            current = sentence
        else:
            current += " " + sentence
    if current.strip():
        chunks.append(current.strip())
    return chunks or [text[:max_chars]]
