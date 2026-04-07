"""
TTS Service — converts text to speech using local Coqui TTS or pyttsx3 fallback.
Supports SSML, chapter-based segmentation, and podcast assembly with intro/outro.
"""
import uuid
import asyncio
from pathlib import Path
from typing import Optional

import structlog

logger = structlog.get_logger()


class TTSService:
    """
    Wraps local TTS engines.
    Priority: Coqui TTS (high quality) → pyttsx3 (offline fallback)
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir or "/app/media/audio")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def synthesize(
        self,
        text: str,
        voice_id: str = "tts_models/en/ljspeech/tacotron2-DDC",
        speaking_rate: float = 1.0,
        output_filename: Optional[str] = None,
    ) -> str:
        """Synthesize text to audio file. Returns file path."""
        filename = output_filename or f"tts_{uuid.uuid4()}.wav"
        filepath = self.output_dir / filename

        # Try Coqui TTS first
        success = await asyncio.get_event_loop().run_in_executor(
            None, self._coqui_tts, text, voice_id, str(filepath)
        )

        if not success:
            # Fallback to pyttsx3
            await asyncio.get_event_loop().run_in_executor(
                None, self._pyttsx3_tts, text, str(filepath), speaking_rate
            )

        logger.info("tts_synthesized", path=str(filepath), chars=len(text))
        return str(filepath)

    async def synthesize_podcast(
        self,
        episode: dict,
        theme_spec: dict,
    ) -> str:
        """
        Assemble a full podcast episode:
        1. Synthesize each chapter segment
        2. Concatenate with intro/outro/bg music using ffmpeg
        Returns final audio file path.
        """
        audio_cfg   = theme_spec.get("audio", {})
        voice_id    = audio_cfg.get("tts_voice", "tts_models/en/ljspeech/tacotron2-DDC")
        rate        = audio_cfg.get("speaking_rate", 1.0)
        intro_path  = audio_cfg.get("intro_path")
        outro_path  = audio_cfg.get("outro_path")
        bg_music    = audio_cfg.get("bg_music_path")

        chapter_files = []
        for chapter in episode.get("chapters", []):
            script = chapter.get("script_segment", "")
            if not script:
                continue
            # Use SSML if available, strip tags for plain TTS
            import re
            plain = re.sub(r'<[^>]+>', '', chapter.get("tts_ssml", script))
            path  = await self.synthesize(plain, voice_id, rate)
            chapter_files.append(path)

        if not chapter_files:
            return ""

        # Assemble with ffmpeg
        final_path = await asyncio.get_event_loop().run_in_executor(
            None,
            self._assemble_audio,
            chapter_files,
            intro_path,
            outro_path,
            bg_music,
        )
        return final_path

    async def get_duration(self, filepath: str) -> float:
        """Get audio duration in seconds."""
        try:
            import subprocess
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
                 "-of", "csv=p=0", filepath],
                capture_output=True, text=True
            )
            return float(result.stdout.strip())
        except Exception:
            return 0.0

    # ── private ───────────────────────────────────────────────────────────────

    def _coqui_tts(self, text: str, model_name: str, output_path: str) -> bool:
        try:
            from TTS.api import TTS
            tts = TTS(model_name=model_name, progress_bar=False)
            tts.tts_to_file(text=text, file_path=output_path)
            return True
        except Exception as e:
            logger.warning("coqui_tts_failed", error=str(e))
            return False

    def _pyttsx3_tts(self, text: str, output_path: str, rate: float = 1.0) -> bool:
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", int(150 * rate))
            engine.save_to_file(text, output_path)
            engine.runAndWait()
            return True
        except Exception as e:
            logger.warning("pyttsx3_tts_failed", error=str(e))
            return False

    def _assemble_audio(
        self,
        chapter_files: list,
        intro_path: Optional[str],
        outro_path: Optional[str],
        bg_music_path: Optional[str],
    ) -> str:
        """Use ffmpeg to concatenate audio segments."""
        import subprocess
        import tempfile

        all_files = []
        if intro_path and Path(intro_path).exists():
            all_files.append(intro_path)
        all_files.extend(chapter_files)
        if outro_path and Path(outro_path).exists():
            all_files.append(outro_path)

        if not all_files:
            return ""

        # Write concat list
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            for fp in all_files:
                f.write(f"file '{fp}'\n")
            concat_list = f.name

        output_path = str(self.output_dir / f"podcast_{uuid.uuid4()}.mp3")

        try:
            if bg_music_path and Path(bg_music_path).exists():
                # Mix bg music at low volume
                subprocess.run([
                    "ffmpeg", "-y",
                    "-f", "concat", "-safe", "0", "-i", concat_list,
                    "-stream_loop", "-1", "-i", bg_music_path,
                    "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:weights=1 0.1[a]",
                    "-map", "[a]", "-codec:a", "libmp3lame", "-q:a", "2",
                    output_path,
                ], check=True, capture_output=True)
            else:
                subprocess.run([
                    "ffmpeg", "-y",
                    "-f", "concat", "-safe", "0", "-i", concat_list,
                    "-codec:a", "libmp3lame", "-q:a", "2",
                    output_path,
                ], check=True, capture_output=True)
        except Exception as e:
            logger.error("ffmpeg_assembly_failed", error=str(e))
            # Return first chapter file as fallback
            return chapter_files[0] if chapter_files else ""

        return output_path
