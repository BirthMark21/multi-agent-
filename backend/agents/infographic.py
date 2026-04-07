"""
Infographic Agent — generates visual infographic layouts from research data.
Outputs: structured layout with sections, data points, visual suggestions, and color scheme.
"""
import json
import re
import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class InfographicAgent(BaseAgent):
    name = "infographic"

    async def execute(self, state: dict) -> dict:
        """
        Inputs:
          report_data   dict  — research content
          theme_spec    dict  — from ThemeAgent (optional)
          infographic_type str — timeline | comparison | process | stats | hierarchy
          orientation   str   — portrait | landscape | square

        Outputs:
          infographic_layout dict — complete layout specification
        """
        report_data = state.get("report_data", {})
        theme_spec = state.get("theme_spec", {})
        infographic_type = state.get("infographic_type", "stats")
        orientation = state.get("orientation", "portrait")

        title = report_data.get("title", "Infographic")
        summary = report_data.get("summary", "")
        sections = report_data.get("sections", [])

        colors = theme_spec.get("colors", {
            "primary": "#4F46E5",
            "secondary": "#7C3AED",
            "accent": "#06B6D4",
            "background": "#FFFFFF",
            "text": "#111827",
        })

        sections_text = "\n".join([
            f"- {s['heading']}: {s['content'][:200]}"
            for s in sections[:5]
        ])

        dimensions = {
            "portrait": "800x1200",
            "landscape": "1200x800",
            "square": "1080x1080",
        }

        prompt = f"""Design an infographic layout for this research.

TITLE: {title}
SUMMARY: {summary}
KEY SECTIONS:
{sections_text}

INFOGRAPHIC SPECS:
- Type: {infographic_type}
- Orientation: {orientation} ({dimensions[orientation]})
- Color scheme: Primary {colors['primary']}, Accent {colors['accent']}

Create a JSON layout with this EXACT structure:
{{
  "title": "Infographic title",
  "subtitle": "One-line subtitle",
  "dimensions": "{dimensions[orientation]}",
  "sections": [
    {{
      "section_number": 1,
      "type": "header|stat|text|icon_list|timeline|comparison|chart",
      "heading": "Section heading",
      "content": "Text content or data",
      "visual_element": "icon|chart|illustration|photo",
      "visual_suggestion": "Description of visual to use",
      "data_points": [
        {{"label": "Metric name", "value": "123", "unit": "%"}}
      ],
      "position": "top|middle|bottom",
      "color": "{colors['primary']}"
    }}
  ],
  "footer": {{
    "source_attribution": "Source: Research Report",
    "branding": "Logo placement: bottom-right",
    "cta": "Call to action text"
  }},
  "design_notes": {{
    "font_heading": "Bold, 48pt",
    "font_body": "Regular, 18pt",
    "icon_style": "line|solid|duotone",
    "spacing": "generous|compact",
    "visual_hierarchy": "Top-down flow with clear sections"
  }}
}}

Generate the complete infographic layout:"""

        from config.settings import settings
        raw = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)

        try:
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            layout = json.loads(match.group()) if match else {}
        except Exception:
            layout = self._fallback_layout(title, summary, sections, colors, orientation)

        # Attach theme metadata
        layout["theme"] = {
            "colors": colors,
            "dimensions": dimensions[orientation],
            "orientation": orientation,
            "type": infographic_type,
        }

        state["infographic_layout"] = layout
        state["content_type"] = "infographic"
        logger.info("infographic_generated", title=title, sections=len(layout.get("sections", [])))
        return state

    def _fallback_layout(self, title: str, summary: str, sections: list, colors: dict, orientation: str) -> dict:
        """Minimal fallback if LLM JSON parsing fails."""
        layout_sections = []
        
        # Header
        layout_sections.append({
            "section_number": 1,
            "type": "header",
            "heading": title,
            "content": summary[:150],
            "visual_element": "illustration",
            "visual_suggestion": "Abstract header graphic",
            "data_points": [],
            "position": "top",
            "color": colors["primary"],
        })

        # Stats from sections
        for i, section in enumerate(sections[:4], start=2):
            layout_sections.append({
                "section_number": i,
                "type": "stat",
                "heading": section["heading"],
                "content": section["content"][:100],
                "visual_element": "icon",
                "visual_suggestion": f"Icon representing {section['heading']}",
                "data_points": [],
                "position": "middle",
                "color": colors["accent"] if i % 2 == 0 else colors["secondary"],
            })

        return {
            "title": title,
            "subtitle": summary[:80],
            "dimensions": "800x1200" if orientation == "portrait" else "1200x800",
            "sections": layout_sections,
            "footer": {
                "source_attribution": "Source: AI Research",
                "branding": "Logo: bottom-right",
                "cta": "Learn more",
            },
            "design_notes": {
                "font_heading": "Bold, 48pt",
                "font_body": "Regular, 18pt",
                "icon_style": "line",
                "spacing": "generous",
                "visual_hierarchy": "Top-down with clear sections",
            },
        }
