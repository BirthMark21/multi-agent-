"""
Podcast / Audio Agent — produces a complete podcast episode package.
Outputs: episode script, show notes, chapter markers, transcript,
         guest Q&A prompts, and a TTS-ready segmented script.
Consumes theme_spec from ThemeAgent for voice/music branding.
"""
import json
import re
import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class PodcastAgent(BaseAgent):
    name = "podcast_agent"

    async def execute(self, state: dict) -> dict:
        """
        Inputs:
          report_data      dict  — research content
          theme_spec       dict  — from ThemeAgent (optional)
          episode_format   str   — solo | interview | panel | narrative
          duration_min     int   — target episode length (default 20)
          tone             str   — conversational | educational | storytelling | debate
          host_name        str   — host name for script
          guest_name       str   — guest name (for interview format)
          podcast_name     str   — show name

        Outputs:
          podcast_episode  dict  — complete episode package
        """
        report_data    = state.get("report_data", {})
        theme_spec     = state.get("theme_spec", {})
        episode_format = state.get("episode_format", "solo")
        duration_min   = state.get("duration_min", 20)
        tone           = state.get("tone", "conversational")
        host_name      = state.get("host_name", "Host")
        guest_name     = state.get("guest_name", "Guest")
        podcast_name   = state.get("podcast_name", theme_spec.get("brand_name", "The Podcast"))

        title   = report_data.get("title", "Episode")
        summary = report_data.get("summary", "")
        sections = report_data.get("sections", [])

        tts_voice    = theme_spec.get("audio", {}).get("tts_voice", "en-US-Neural2-D")
        speaking_rate = theme_spec.get("audio", {}).get("speaking_rate", 1.0)

        sections_text = "\n".join(
            f"- {s['heading']}: {s['content'][:300]}" for s in sections
        )

        # Words per minute for TTS estimation
        wpm = int(150 * speaking_rate)
        target_words = duration_min * wpm

        format_instructions = {
            "solo":      f"Single host ({host_name}) speaking directly to audience",
            "interview": f"Interview between {host_name} (host) and {guest_name} (guest). Alternate dialogue.",
            "panel":     f"Panel discussion with {host_name} moderating multiple perspectives",
            "narrative": f"Narrative storytelling by {host_name} with scene-setting and examples",
        }

        prompt = f"""You are a professional podcast producer. Create a complete podcast episode package.

SHOW: {podcast_name}
EPISODE TOPIC: {title}
RESEARCH SUMMARY: {summary}
KEY POINTS:
{sections_text}

EPISODE SPECS:
- Format: {episode_format} — {format_instructions.get(episode_format, '')}
- Target duration: {duration_min} minutes (~{target_words} words)
- Tone: {tone}
- TTS Voice: {tts_voice}

Produce a JSON episode package with this EXACT structure:
{{
  "episode_title": "Catchy episode title",
  "episode_number": 1,
  "tagline": "One-sentence episode hook",
  "chapters": [
    {{
      "number": 1,
      "title": "Chapter name",
      "timestamp": "00:00",
      "duration_min": 2,
      "script_segment": "Full spoken script for this chapter (~{wpm * 2} words)",
      "speaker": "{host_name}",
      "tts_ssml": "<speak><prosody rate='medium'>Script with SSML tags</prosody></speak>",
      "sound_cue": "intro_music|transition|silence|outro_music|none"
    }}
  ],
  "show_notes": {{
    "summary": "2-3 paragraph episode summary for show notes",
    "key_takeaways": ["takeaway 1", "takeaway 2", "takeaway 3"],
    "resources": ["resource 1", "resource 2"],
    "timestamps": ["00:00 - Intro", "02:00 - Topic 1"],
    "cta": "Call to action for listeners"
  }},
  "transcript": "Full episode transcript with speaker labels",
  "seo": {{
    "description": "SEO-optimized episode description (150 chars)",
    "tags": ["tag1", "tag2"],
    "keywords": ["keyword1", "keyword2"]
  }},
  "social_clips": [
    {{
      "platform": "twitter",
      "text": "Shareable quote or insight from episode",
      "timestamp": "05:30"
    }}
  ]
}}

Generate the complete episode package:"""

        from config.settings import settings
        raw = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)

        try:
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            episode = json.loads(match.group()) if match else {}
        except Exception:
            episode = self._fallback_episode(title, summary, host_name, duration_min, wpm)

        # Attach production metadata
        episode["production"] = {
            "tts_voice":     tts_voice,
            "speaking_rate": speaking_rate,
            "intro_path":    theme_spec.get("audio", {}).get("intro_path"),
            "outro_path":    theme_spec.get("audio", {}).get("outro_path"),
            "bg_music_path": theme_spec.get("audio", {}).get("bg_music_path"),
            "format":        episode_format,
            "podcast_name":  podcast_name,
        }

        state["podcast_episode"] = episode
        state["content_type"]    = "podcast"
        logger.info("podcast_episode_generated", title=title, chapters=len(episode.get("chapters", [])))
        return state

    def _fallback_episode(
        self, title: str, summary: str, host: str, duration_min: int, wpm: int
    ) -> dict:
        chapters = []
        chapter_titles = ["Introduction", "Main Discussion", "Key Insights", "Conclusion"]
        for i, ct in enumerate(chapter_titles[:max(2, duration_min // 5)]):
            start_min = i * (duration_min // 4)
            chapters.append({
                "number":       i + 1,
                "title":        ct,
                "timestamp":    f"{start_min:02d}:00",
                "duration_min": duration_min // 4,
                "script_segment": summary[i * 200:(i + 1) * 200] or f"Discussion of {ct}.",
                "speaker":      host,
                "tts_ssml":     f"<speak>{summary[i * 200:(i + 1) * 200]}</speak>",
                "sound_cue":    "intro_music" if i == 0 else ("outro_music" if i == len(chapter_titles) - 1 else "none"),
            })
        return {
            "episode_title": title,
            "episode_number": 1,
            "tagline":        summary[:100],
            "chapters":       chapters,
            "show_notes": {
                "summary":        summary[:500],
                "key_takeaways":  [],
                "resources":      [],
                "timestamps":     [f"{c['timestamp']} - {c['title']}" for c in chapters],
                "cta":            "Subscribe and leave a review!",
            },
            "transcript":     "\n\n".join(f"{host}: {c['script_segment']}" for c in chapters),
            "seo":            {"description": summary[:150], "tags": [], "keywords": []},
            "social_clips":   [],
        }
