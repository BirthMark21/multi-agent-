"""
Themed Presentation Service — renders a brand-styled PPTX from a presentation
outline + theme_spec produced by ThemeAgent.
Uses python-pptx with full colour, font, and layout application.
"""
import uuid
from pathlib import Path
from typing import Optional

import structlog

logger = structlog.get_logger()


class ThemedPresentationService:
    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir or "/app/exports")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def render(self, outline: str, theme_spec: dict, title: str) -> str:
        """
        Parse the LLM outline text and render a themed PPTX.
        Returns the file path.
        """
        from pptx import Presentation
        from pptx.util import Inches, Pt, Emu
        from pptx.dml.color import RGBColor
        from pptx.enum.text import PP_ALIGN

        style = theme_spec.get("theme_pptx_style") or self._default_style()
        slides_data = self._parse_outline(outline)

        prs = Presentation()
        prs.slide_width  = Inches(13.33)
        prs.slide_height = Inches(7.5)

        for i, slide_data in enumerate(slides_data):
            layout = prs.slide_layouts[1] if i > 0 else prs.slide_layouts[0]
            slide  = prs.slides.add_slide(layout)

            # Background colour
            self._set_background(slide, style["background_rgb"])

            # Title
            if slide.shapes.title:
                tf = slide.shapes.title.text_frame
                tf.text = slide_data["title"]
                self._style_run(
                    tf.paragraphs[0].runs[0] if tf.paragraphs[0].runs else tf.paragraphs[0].add_run(),
                    style["primary_rgb"],
                    style["font_heading"],
                    Pt(32 if i == 0 else 24),
                    bold=True,
                )

            # Body / bullets
            if len(slide.placeholders) > 1:
                body_tf = slide.placeholders[1].text_frame
                body_tf.word_wrap = True
                bullets = slide_data.get("bullets", [])
                for j, bullet in enumerate(bullets[:7]):
                    para = body_tf.paragraphs[j] if j < len(body_tf.paragraphs) else body_tf.add_paragraph()
                    para.text = bullet
                    para.level = 0
                    if para.runs:
                        self._style_run(
                            para.runs[0],
                            style["text_rgb"],
                            style["font_body"],
                            Pt(16),
                        )

            # Accent bar at bottom
            self._add_accent_bar(slide, style["accent_rgb"], prs.slide_width, prs.slide_height)

            # Logo if provided
            logo = theme_spec.get("logo_path")
            if logo and Path(logo).exists():
                try:
                    slide.shapes.add_picture(logo, Inches(11.5), Inches(0.2), height=Inches(0.6))
                except Exception:
                    pass

        filename = f"presentation_{uuid.uuid4()}.pptx"
        filepath = self.output_dir / filename
        prs.save(str(filepath))
        logger.info("themed_pptx_rendered", path=str(filepath), slides=len(slides_data))
        return str(filepath)

    # ── private helpers ───────────────────────────────────────────────────────

    def _parse_outline(self, outline: str) -> list:
        """Parse the LLM outline text into slide dicts."""
        import re
        slides = []
        blocks = re.split(r'SLIDE\s+\d+[:\-]?', outline, flags=re.IGNORECASE)
        for block in blocks:
            block = block.strip()
            if not block:
                continue
            lines  = [l.strip() for l in block.splitlines() if l.strip()]
            title  = lines[0] if lines else "Slide"
            bullets = []
            for line in lines[1:]:
                # Skip speaker notes and visual suggestions
                if any(line.lower().startswith(p) for p in ("speaker", "visual", "note", "b-roll")):
                    break
                clean = re.sub(r'^[-•*]\s*', '', line)
                if clean:
                    bullets.append(clean)
            slides.append({"title": title, "bullets": bullets})
        return slides or [{"title": "Presentation", "bullets": []}]

    @staticmethod
    def _set_background(slide, rgb: tuple):
        from pptx.util import Pt
        from pptx.dml.color import RGBColor
        from pptx.oxml.ns import qn
        from lxml import etree

        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(*rgb)

    @staticmethod
    def _style_run(run, rgb: tuple, font_name: str, size, bold: bool = False):
        from pptx.dml.color import RGBColor
        run.font.color.rgb = RGBColor(*rgb)
        run.font.name      = font_name
        run.font.size      = size
        run.font.bold      = bold

    @staticmethod
    def _add_accent_bar(slide, rgb: tuple, width, height):
        from pptx.util import Inches, Pt, Emu
        from pptx.dml.color import RGBColor

        bar_height = Inches(0.08)
        shape = slide.shapes.add_shape(
            1,  # MSO_SHAPE_TYPE.RECTANGLE
            0, height - bar_height, width, bar_height,
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor(*rgb)
        shape.line.fill.background()

    @staticmethod
    def _default_style() -> dict:
        return {
            "primary_rgb":    (79, 70, 229),
            "secondary_rgb":  (124, 58, 237),
            "accent_rgb":     (6, 182, 212),
            "background_rgb": (250, 250, 250),
            "text_rgb":       (17, 24, 39),
            "font_heading":   "Calibri",
            "font_body":      "Calibri",
            "slide_layout":   "modern",
        }
