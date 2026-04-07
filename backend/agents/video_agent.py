"""
Video Agent — full video production pipeline.
Produces: scene breakdown, voiceover script per scene, caption SRT,
          B-roll keywords, lower-third text, and a ffmpeg assembly manifest.
Consumes theme_spec from ThemeAgent if available.
"""
import json
import re
import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class VideoAgent(BaseAgent):
    name = "video_agent"

    async def execute(self, state: dict) -> dict:
        """
        Inputs:
          report_data   dict  — research content
          theme_spec    dict  — from ThemeAgent (optional)
          video_type    str   — explainer | short | reel | slideshow | documentary
          duration_min  int   — target duration in minutes (default 5)
          tone          str   — engaging | professional | casual | educational
          target_platform str — youtube | tiktok | instagram | linkedin

        Outputs:
          video_production dict — complete production package
        """
        report_data     = state.get("report_data", {})
        theme_spec      = state.get("theme_spec", {})
        video_type      = state.get("video_type", "explainer")
        duration_min    = state.get("duration_min", 5)
        tone            = state.get("tone", "engaging")
        platform        = state.get("target_platform", "youtube")

        title   = report_data.get("title", "Video")
        summary = report_data.get("summary", "")
        sections = report_data.get("sections", [])

        brand_name  = theme_spec.get("brand_name", "")
        brand_color = theme_spec.get("colors", {}).get("primary", "#4F46E5")
        lower_third = theme_spec.get("video", {}).get("lower_third_style", "minimal")
        resolution  = theme_spec.get("video", {}).get("resolution", "1920x1080")

        # Platform-specific constraints
        platform_specs = {
            "youtube":   {"aspect": "16:9", "max_min": 60,  "caption_style": "standard"},
            "tiktok":    {"aspect": "9:16", "max_min": 3,   "caption_style": "bold"},
            "instagram": {"aspect": "1:1",  "max_min": 1,   "caption_style": "minimal"},
            "linkedin":  {"aspect": "16:9", "max_min": 10,  "caption_style": "professional"},
        }
        pspec = platform_specs.get(platform, platform_specs["youtube"])
        duration_min = min(duration_min, pspec["max_min"])

        sections_text = "\n".join(
            f"- {s['heading']}: {s['content'][:200]}" for s in sections
        )

        prompt = f"""You are a professional video producer. Create a complete video production package.

TITLE: {title}
SUMMARY: {summary}
KEY SECTIONS:
{sections_text}

VIDEO SPECS:
- Type: {video_type}
- Duration: {duration_min} minutes
- Platform: {platform} ({pspec['aspect']} aspect ratio)
- Tone: {tone}
- Brand: {brand_name or 'N/A'}

Produce a JSON production package with this EXACT structure:
{{
  "title": "Video title",
  "hook": "Opening hook sentence (first 3 seconds)",
  "scenes": [
    {{
      "scene_number": 1,
      "timestamp_start": "00:00",
      "timestamp_end": "00:30",
      "scene_type": "intro|talking_head|b_roll|screen_record|animation|outro",
      "voiceover": "Exact voiceover script for this scene",
      "on_screen_text": "Text overlay (max 8 words)",
      "lower_third": "Name/Title text if applicable",
      "b_roll_keywords": ["keyword1", "keyword2"],
      "visual_direction": "What the camera/animation should show",
      "transition": "cut|fade|dissolve|wipe"
    }}
  ],
  "captions_srt": "Full SRT caption file content",
  "chapters": [
    {{"time": "00:00", "title": "Chapter name"}}
  ],
  "description": "YouTube/platform description with timestamps",
  "tags": ["tag1", "tag2"],
  "thumbnail_prompt": "Stable Diffusion prompt for thumbnail"
}}

Generate the complete production package:"""

        from config.settings import settings
        raw = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)

        try:
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            production = json.loads(match.group()) if match else {}
        except Exception:
            production = self._fallback_production(title, summary, duration_min)

        # Attach brand/theme metadata
        production["brand"] = {
            "name":        brand_name,
            "color":       brand_color,
            "lower_third": lower_third,
            "resolution":  resolution,
            "aspect":      pspec["aspect"],
        }
        production["assembly_manifest"] = self._build_manifest(production, theme_spec)

        state["video_production"] = production
        state["content_type"]     = f"video_{video_type}"
        logger.info("video_production_generated", title=title, scenes=len(production.get("scenes", [])))
        return state

    def _fallback_production(self, title: str, summary: str, duration_min: int) -> dict:
        """Minimal fallback if LLM JSON parsing fails."""
        scenes_per_min = 2
        scenes = []
        for i in range(duration_min * scenes_per_min):
            start_sec = i * 30
            end_sec   = start_sec + 30
            scenes.append({
                "scene_number":    i + 1,
                "timestamp_start": f"{start_sec // 60:02d}:{start_sec % 60:02d}",
                "timestamp_end":   f"{end_sec // 60:02d}:{end_sec % 60:02d}",
                "scene_type":      "talking_head",
                "voiceover":       summary[i * 100:(i + 1) * 100] if i < len(summary) // 100 else "",
                "on_screen_text":  "",
                "lower_third":     "",
                "b_roll_keywords": [],
                "visual_direction": "Speaker on camera",
                "transition":      "cut",
            })
        return {
            "title":            title,
            "hook":             summary[:100],
            "scenes":           scenes,
            "captions_srt":     "",
            "chapters":         [{"time": "00:00", "title": "Introduction"}],
            "description":      summary[:500],
            "tags":             [],
            "thumbnail_prompt": f"Professional thumbnail for {title}",
        }

    def _build_manifest(self, production: dict, theme_spec: dict) -> dict:
        """Build an ffmpeg-style assembly manifest for video rendering."""
        video_cfg = theme_spec.get("video", {})
        return {
            "intro":      video_cfg.get("intro_path"),
            "outro":      video_cfg.get("outro_path"),
            "bg_music":   video_cfg.get("bg_music_path"),
            "resolution": video_cfg.get("resolution", "1920x1080"),
            "fps":        video_cfg.get("fps", 30),
            "scenes":     [
                {
                    "number":     s["scene_number"],
                    "duration":   self._ts_to_sec(s["timestamp_end"]) - self._ts_to_sec(s["timestamp_start"]),
                    "type":       s["scene_type"],
                    "transition": s.get("transition", "cut"),
                    "text":       s.get("on_screen_text", ""),
                    "lower_third": s.get("lower_third", ""),
                }
                for s in production.get("scenes", [])
            ],
        }

    @staticmethod
    def _ts_to_sec(ts: str) -> int:
        parts = ts.split(":")
        try:
            return int(parts[0]) * 60 + int(parts[1])
        except Exception:
            return 0
