import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class VideoScriptAgent(BaseAgent):
    name = "video_script"

    async def execute(self, state: dict) -> dict:
        """Generate YouTube video script with timestamps and B-roll notes."""
        report_data = state.get("report_data", {})
        video_length = state.get("video_length", 10)  # minutes
        tone = state.get("tone", "engaging")
        
        prompt = self._build_script_prompt(report_data, video_length, tone)
        
        from config.settings import settings
        script = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
        
        state["video_script"] = script
        state["content_type"] = "video_script"
        return state

    def _build_script_prompt(self, report_data: dict, video_length: int, tone: str) -> str:
        title = report_data.get("title", "")
        summary = report_data.get("summary", "")
        sections = report_data.get("sections", [])
        
        sections_text = "\n".join([f"- {s['heading']}: {s['content'][:200]}..." for s in sections])
        
        return f"""Create a YouTube video script with timestamps and B-roll suggestions.

TOPIC: {title}
SUMMARY: {summary}
KEY POINTS:
{sections_text}

REQUIREMENTS:
- Target length: {video_length} minutes
- Tone: {tone}
- Include: Hook (0:00-0:30), Intro (0:30-1:00), Main content, Conclusion, CTA
- Add timestamps for each section
- Suggest B-roll footage for visual interest
- Include on-screen text suggestions
- Natural, conversational delivery

Format:
[00:00] HOOK
Script: ...
B-roll: ...

[00:30] INTRO
Script: ...
etc.

Generate the complete video script:"""
