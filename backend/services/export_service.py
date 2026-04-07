import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Union
from core.entities.report import Report

EXPORT_DIR = Path("/tmp/exports")
EXPORT_DIR.mkdir(exist_ok=True)


class ExportService:
    def export_markdown(self, report: Report) -> str:
        lines = [f"# {report.title}\n", f"{report.summary}\n\n"]
        for section in report.sections:
            lines.append(f"## {section.heading}\n\n{section.content}\n\n")
            if section.citations:
                lines.append("**Sources:**\n")
                for c in section.citations:
                    lines.append(f"- [{c.title}]({c.source_url}) (credibility: {c.credibility_score:.1f})\n")
            lines.append("\n")
        path = EXPORT_DIR / f"{report.id}.md"
        path.write_text("".join(lines))
        return str(path)

    def export_pdf(self, report: Report) -> str:
        try:
            from weasyprint import HTML
            md_path = self.export_markdown(report)
            html_content = self._md_to_html(Path(md_path).read_text(), report.title)
            pdf_path = EXPORT_DIR / f"{report.id}.pdf"
            HTML(string=html_content).write_pdf(str(pdf_path))
            return str(pdf_path)
        except ImportError:
            return self.export_markdown(report)

    def export_docx(self, report: Report) -> str:
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()

        # Title
        title = doc.add_heading(report.title, 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Summary
        doc.add_heading("Executive Summary", level=1)
        doc.add_paragraph(report.summary)
        doc.add_paragraph()

        # Sections
        for section in report.sections:
            doc.add_heading(section.heading, level=2)
            doc.add_paragraph(section.content)

            if section.citations:
                doc.add_heading("Sources", level=3)
                for c in section.citations:
                    p = doc.add_paragraph(style="List Bullet")
                    run = p.add_run(c.title or c.source_url)
                    run.font.color.rgb = RGBColor(0x00, 0x56, 0xD2)
                    p.add_run(f" (credibility: {c.credibility_score:.1f})")

            doc.add_paragraph()

        path = EXPORT_DIR / f"{report.id}.docx"
        doc.save(str(path))
        return str(path)

    def export_pptx(self, report: Report) -> str:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor

        prs = Presentation()
        prs.slide_width = Inches(13.33)
        prs.slide_height = Inches(7.5)

        # Title slide
        slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(slide_layout)
        slide.shapes.title.text = report.title
        slide.placeholders[1].text = report.summary[:200]

        # One slide per section
        for section in report.sections:
            slide_layout = prs.slide_layouts[1]
            slide = prs.slides.add_slide(slide_layout)
            slide.shapes.title.text = section.heading[:80]

            tf = slide.placeholders[1].text_frame
            tf.word_wrap = True
            # Truncate content to fit slide
            content_lines = section.content[:600].split("\n")
            for i, line in enumerate(content_lines[:8]):
                if i == 0:
                    tf.paragraphs[0].text = line
                else:
                    p = tf.add_paragraph()
                    p.text = line

        path = EXPORT_DIR / f"{report.id}.pptx"
        prs.save(str(path))
        return str(path)

    def export_json(self, report: Report) -> str:
        data = {
            "id": str(report.id),
            "title": report.title,
            "summary": report.summary,
            "version": report.version,
            "created_at": report.created_at.isoformat() if report.created_at else None,
            "sections": [
                {
                    "heading": s.heading,
                    "content": s.content,
                    "citations": [
                        {
                            "url": c.source_url,
                            "title": c.title,
                            "excerpt": c.excerpt,
                            "credibility_score": c.credibility_score,
                        }
                        for c in s.citations
                    ],
                }
                for s in report.sections
            ],
        }
        path = EXPORT_DIR / f"{report.id}.json"
        path.write_text(json.dumps(data, indent=2))
        return str(path)

    def export_rss(self, reports: list, feed_title: str = "Research Reports") -> str:
        items = []
        for report in reports:
            pub_date = report.created_at.strftime("%a, %d %b %Y %H:%M:%S +0000") if report.created_at else ""
            items.append(f"""    <item>
      <title><![CDATA[{report.title}]]></title>
      <description><![CDATA[{report.summary}]]></description>
      <pubDate>{pub_date}</pubDate>
      <guid>{report.id}</guid>
    </item>""")

        rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{feed_title}</title>
    <description>AI-generated research reports</description>
    <lastBuildDate>{datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S +0000")}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>"""
        path = EXPORT_DIR / "feed.rss"
        path.write_text(rss)
        return str(path)

    def export_content_docx(self, title: str, content: str, content_id: str) -> str:
        """Export a content piece (blog, etc.) to DOCX."""
        from docx import Document
        doc = Document()
        doc.add_heading(title, 0)
        for para in content.split("\n\n"):
            para = para.strip()
            if not para:
                continue
            if para.startswith("## "):
                doc.add_heading(para[3:], level=2)
            elif para.startswith("# "):
                doc.add_heading(para[2:], level=1)
            elif para.startswith("### "):
                doc.add_heading(para[4:], level=3)
            else:
                doc.add_paragraph(para)
        path = EXPORT_DIR / f"content_{content_id}.docx"
        doc.save(str(path))
        return str(path)

    def _md_to_html(self, markdown_text: str, title: str) -> str:
        import markdown
        body = markdown.markdown(markdown_text)
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
        <title>{title}</title>
        <style>body{{font-family:Arial,sans-serif;max-width:800px;margin:auto;padding:2rem}}</style>
        </head><body>{body}</body></html>"""
