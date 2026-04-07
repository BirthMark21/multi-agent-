"""
Podcast Script Agent — converts research into a full podcast episode script.
Supports solo, interview (host + guest), and panel formats.
"""
import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()

FORMATS = {
    "solo": "Single host narrating and explaining the research findings.",
    "interview": "Host interviews an expert guest. Host asks questions, guest answers.",
    "panel": "Host moderates a panel of 2-3 experts discussing different angles.",
}


class PodcastScriptAgent(BaseAgent):
    name = "podcast_script"

    async def execute(self, state: dict) -> dict:
        report_data  = state.get("report_data", {})
        format_type  = state.get("podcast_format", "solo")   # solo | interview | panel
        duration_min = state.get("duration_minutes", 20)
        tone         = state.get("tone", "conversational")
        show_name    = state.get("show_name", "The Research Podcast")
        episode_num  = state.get("episode_number", 1)

        sections_text = "\n".join([
            f"- {s['heading']}: {s['content'][:250]}"
            for s in report_data.get("sections", [])
        ])

        format_desc = FORMATS.get(format_type, FORMATS["solo"])

        prompt = f"""Write a complete {duration_min}-minute podcast episode script.

SHOW: {show_name} — Episode {episode_num}
TOPIC: {report_data.get('title', '')}
RESEARCH SUMMARY: {report_data.get('summary', '')}
KEY FINDINGS:
{sections_text}

FORMAT: {format_type.upper()} — {format_desc}
TONE: {tone}

SCRIPT STRUCTURE:
1. [INTRO - 1 min] Catchy hook, show intro jingle cue, host intro
2. [TOPIC INTRO - 2 min] Why this topic matters today
3. [MAIN CONTENT - {duration_min - 5} min] Deep dive into findings
   - Cover each key section naturally
   - Add transitions between topics
   - Include "did you know" moments for engagement
4. [TAKEAWAYS - 1 min] 3 key listener takeaways
5. [OUTRO - 1 min] CTA (subscribe/review), next episode teaser, sign-off

FORMATTING RULES:
- Use [HOST], [GUEST], [PANEL_A], [PANEL_B] speaker labels
- Mark audio cues: [MUSIC_FADE_IN], [MUSIC_FADE_OUT], [PAUSE], [SFX: ...]
- Mark ad breaks: [AD_BREAK] if duration > 15 min
- Natural speech patterns — contractions, short sentences, rhetorical questions
- Estimated word count: {duration_min * 130} words (130 wpm average)

Generate the complete podcast script:"""

        from config.settings import settings
        script = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)

        state["podcast_script"] = script
        state["audio_script"]   = script
        state["content_type"]   = "podcast"
        state["estimated_duration_minutes"] = duration_min
        return state
