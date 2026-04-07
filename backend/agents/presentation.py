import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class PresentationAgent(BaseAgent):
    name = "presentation"

    async def execute(self, state: dict) -> dict:
        report_data = state.get("report_data", {})
        slide_count = state.get("slide_count", 15)
        tone = state.get("tone", "professional")

        sections_text = "\n".join([
            f"- {s['heading']}: {s['content'][:200]}"
            for s in report_data.get("sections", [])
        ])

        prompt = f"""Create a presentation outline with speaker notes.

TOPIC: {report_data.get('title', '')}
SUMMARY: {report_data.get('summary', '')}
KEY POINTS:
{sections_text}

REQUIREMENTS:
- {slide_count} slides total
- Tone: {tone}
- Include: Title slide, Agenda, Content slides, Summary, Q&A
- Each slide: title, 3-5 bullet points, speaker notes (2-3 sentences)
- Suggest visuals/charts where appropriate

Format each slide as:
SLIDE [N]: [Title]
Bullets:
- ...
Speaker Notes: ...
Visual Suggestion: ...

Generate the complete presentation outline:"""

        from config.settings import settings
        content = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
        state["presentation_content"] = content
        state["content_type"] = "presentation"
        return state
