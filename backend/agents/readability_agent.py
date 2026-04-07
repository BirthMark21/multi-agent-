import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class ReadabilityAgent(BaseAgent):
    name = "readability"

    async def execute(self, state: dict) -> dict:
        content = state.get("blog_content", "")
        target_grade = state.get("target_grade_level", 8)  # Flesch-Kincaid grade

        import textstat
        current_grade = textstat.flesch_kincaid_grade(content)
        flesch_score = textstat.flesch_reading_ease(content)

        if abs(current_grade - target_grade) > 1:
            prompt = f"""Rewrite this content to target a grade {target_grade} reading level.

CURRENT GRADE LEVEL: {current_grade:.1f}
CURRENT FLESCH SCORE: {flesch_score:.1f}
TARGET GRADE: {target_grade}

CONTENT:
{content[:3000]}

Rules:
- Simplify complex sentences (split long ones)
- Replace jargon with plain language
- Keep all key information
- Maintain the original structure and headings
- Target Flesch Reading Ease score of 60-70

Return the improved content:"""

            from config.settings import settings
            improved = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
            state["blog_content"] = improved
            state["readability_improved"] = True
        else:
            state["readability_improved"] = False

        state["readability_scores"] = {
            "flesch_reading_ease": round(flesch_score, 2),
            "flesch_kincaid_grade": round(current_grade, 2),
            "target_grade": target_grade,
        }
        return state
