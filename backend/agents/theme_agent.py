"""
Theme Agent — generates a brand-aware visual theme for PPT, video, and audio production.
Takes brand identity inputs (colors, fonts, tone, logo) and produces a complete
ThemeSpec that downstream agents (PresentationAgent, VideoAgent, PodcastAgent) consume.
"""
import json
import re
import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()

# Curated palette presets keyed by personality
PALETTE_PRESETS = {
    "corporate": {
        "primary": "#1E3A5F", "secondary": "#2E86AB", "accent": "#F6AE2D",
        "background": "#FFFFFF", "text": "#1A1A2E",
        "font_heading": "Calibri", "font_body": "Calibri",
        "slide_layout": "corporate", "lower_third": "bar",
    },
    "modern": {
        "primary": "#4F46E5", "secondary": "#7C3AED", "accent": "#06B6D4",
        "background": "#FAFAFA", "text": "#111827",
        "font_heading": "Montserrat", "font_body": "Open Sans",
        "slide_layout": "modern", "lower_third": "minimal",
    },
    "bold": {
        "primary": "#E63946", "secondary": "#F4A261", "accent": "#2A9D8F",
        "background": "#1A1A2E", "text": "#EAEAEA",
        "font_heading": "Impact", "font_body": "Roboto",
        "slide_layout": "bold", "lower_third": "bold",
    },
    "minimal": {
        "primary": "#2D2D2D", "secondary": "#555555", "accent": "#AAAAAA",
        "background": "#FFFFFF", "text": "#2D2D2D",
        "font_heading": "Helvetica Neue", "font_body": "Helvetica Neue",
        "slide_layout": "minimal", "lower_third": "minimal",
    },
    "friendly": {
        "primary": "#FF6B6B", "secondary": "#FFE66D", "accent": "#4ECDC4",
        "background": "#FFFDF7", "text": "#2C3E50",
        "font_heading": "Nunito", "font_body": "Nunito",
        "slide_layout": "modern", "lower_third": "rounded",
    },
}


class ThemeAgent(BaseAgent):
    name = "theme_agent"

    async def execute(self, state: dict) -> dict:
        """
        Inputs (from state):
          brand_name       str  — company / creator name
          brand_tone       str  — professional | modern | bold | minimal | friendly
          primary_color    str  — optional hex override e.g. "#FF5733"
          secondary_color  str  — optional hex override
          accent_color     str  — optional hex override
          font_heading     str  — optional font name override
          font_body        str  — optional font name override
          logo_path        str  — optional path to logo file
          report_data      dict — research context for AI colour suggestions
          target_formats   list — ["ppt", "video", "podcast"]

        Outputs added to state:
          theme_spec       dict — complete theme configuration
          theme_css        str  — CSS variables string
          theme_pptx_style dict — python-pptx colour/font config
        """
        brand_name    = state.get("brand_name", "Brand")
        brand_tone    = state.get("brand_tone", "modern")
        target_formats = state.get("target_formats", ["ppt", "video", "podcast"])
        report_data   = state.get("report_data", {})

        # Start from preset
        preset = PALETTE_PRESETS.get(brand_tone, PALETTE_PRESETS["modern"]).copy()

        # Apply any explicit overrides
        for key, field in [
            ("primary_color",   "primary"),
            ("secondary_color", "secondary"),
            ("accent_color",    "accent"),
            ("font_heading",    "font_heading"),
            ("font_body",       "font_body"),
        ]:
            if state.get(key):
                preset[field] = state[key]

        # Ask LLM to refine / suggest based on brand context
        refined = await self._llm_refine(brand_name, brand_tone, preset, report_data)
        preset.update(refined)

        theme_spec = {
            "brand_name":    brand_name,
            "tone":          brand_tone,
            "colors": {
                "primary":    preset["primary"],
                "secondary":  preset["secondary"],
                "accent":     preset["accent"],
                "background": preset["background"],
                "text":       preset["text"],
            },
            "typography": {
                "heading": preset["font_heading"],
                "body":    preset["font_body"],
            },
            "logo_path":     state.get("logo_path"),
            "ppt": {
                "slide_layout":    preset["slide_layout"],
                "slide_transition": state.get("slide_transition", "fade"),
            },
            "video": {
                "lower_third_style": preset["lower_third"],
                "intro_path":        state.get("video_intro_path"),
                "outro_path":        state.get("video_outro_path"),
                "bg_music_path":     state.get("video_bg_music_path"),
                "resolution":        state.get("resolution", "1920x1080"),
                "fps":               state.get("fps", 30),
            },
            "audio": {
                "tts_voice":         state.get("tts_voice", "en-US-Neural2-D"),
                "intro_path":        state.get("podcast_intro_path"),
                "outro_path":        state.get("podcast_outro_path"),
                "bg_music_path":     state.get("podcast_bg_music_path"),
                "speaking_rate":     state.get("speaking_rate", 1.0),
            },
            "target_formats": target_formats,
        }

        state["theme_spec"]       = theme_spec
        state["theme_css"]        = self._to_css(theme_spec)
        state["theme_pptx_style"] = self._to_pptx_style(theme_spec)
        logger.info("theme_generated", brand=brand_name, tone=brand_tone)
        return state

    # ── helpers ──────────────────────────────────────────────────────────────

    async def _llm_refine(
        self, brand_name: str, tone: str, preset: dict, report_data: dict
    ) -> dict:
        """Ask the LLM to suggest micro-adjustments based on brand context."""
        topic = report_data.get("title", "general content")
        prompt = f"""You are a brand designer. Suggest minor refinements to this colour palette
for a brand called "{brand_name}" with a "{tone}" personality creating content about "{topic}".

Current palette:
- Primary:    {preset['primary']}
- Secondary:  {preset['secondary']}
- Accent:     {preset['accent']}
- Background: {preset['background']}
- Text:       {preset['text']}

Return ONLY valid JSON with keys: primary, secondary, accent, background, text.
Keep hex values. Only change if there is a clear brand-fit reason.
Example: {{"primary":"#4F46E5","secondary":"#7C3AED","accent":"#06B6D4","background":"#FAFAFA","text":"#111827"}}"""

        from config.settings import settings
        raw = await self.llm.generate(prompt, model=settings.FAST_LLM_MODEL)
        try:
            match = re.search(r'\{[^}]+\}', raw, re.DOTALL)
            return json.loads(match.group()) if match else {}
        except Exception:
            return {}

    @staticmethod
    def _to_css(spec: dict) -> str:
        c = spec["colors"]
        t = spec["typography"]
        return (
            f":root {{\n"
            f"  --color-primary:    {c['primary']};\n"
            f"  --color-secondary:  {c['secondary']};\n"
            f"  --color-accent:     {c['accent']};\n"
            f"  --color-background: {c['background']};\n"
            f"  --color-text:       {c['text']};\n"
            f"  --font-heading:     '{t['heading']}', sans-serif;\n"
            f"  --font-body:        '{t['body']}', sans-serif;\n"
            f"}}"
        )

    @staticmethod
    def _to_pptx_style(spec: dict) -> dict:
        """Return a dict that PresentationService can apply directly to python-pptx."""
        def hex_to_rgb(h: str):
            h = h.lstrip("#")
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

        c = spec["colors"]
        return {
            "primary_rgb":    hex_to_rgb(c["primary"]),
            "secondary_rgb":  hex_to_rgb(c["secondary"]),
            "accent_rgb":     hex_to_rgb(c["accent"]),
            "background_rgb": hex_to_rgb(c["background"]),
            "text_rgb":       hex_to_rgb(c["text"]),
            "font_heading":   spec["typography"]["heading"],
            "font_body":      spec["typography"]["body"],
            "slide_layout":   spec["ppt"]["slide_layout"],
        }
