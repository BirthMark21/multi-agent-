import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()

TONE_DESCRIPTIONS = {
    "professional": "formal, authoritative, data-driven, third-person where appropriate",
    "casual": "conversational, friendly, first-person, contractions allowed",
    "technical": "precise, detailed, uses domain terminology, assumes expert audience",
    "friendly": "warm, approachable, encouraging, uses 'you' and 'we'",
    "humorous": "witty, light-hearted, uses analogies and jokes, still informative",
}


class ToneAdjusterAgent(BaseAgent):
    name = "tone_adjuster"

    async def execute(self, state: dict) -> dict:
        content = state.get("blog_content") or state.get("newsletter_content", "")
        target_tone = state.get("target_tone", "professional")
        brand_voice_samples = state.get("brand_voice_samples", [])

        tone_desc = TONE_DESCRIPTIONS.get(target_tone, target_tone)

        brand_context = ""
        if brand_voice_samples:
            samples_text = "\n---\n".join(brand_voice_samples[:3])
            brand_context = f"\nBRAND VOICE SAMPLES (match this style):\n{samples_text}\n"

        prompt = f"""Rewrite this content in a {target_tone} tone.

TONE DESCRIPTION: {tone_desc}
{brand_context}
ORIGINAL CONTENT:
{content[:4000]}

Rules:
- Preserve all facts, data, and key messages
- Maintain structure and headings
- Only change tone, voice, and style
- Do not add or remove information

Return the tone-adjusted content:"""

        from config.settings import settings
        adjusted = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
        state["blog_content"] = adjusted
        state["applied_tone"] = target_tone
        return state
