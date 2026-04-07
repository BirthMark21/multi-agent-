import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class AdCopyAgent(BaseAgent):
    name = "ad_copy"

    async def execute(self, state: dict) -> dict:
        report_data = state.get("report_data", {})
        platform = state.get("ad_platform", "google")  # google, facebook, linkedin
        product = state.get("product_name", "Product")
        tone = state.get("tone", "persuasive")

        platform_specs = {
            "google": "Google Ads: 3 headlines (30 chars each), 2 descriptions (90 chars each), display URL",
            "facebook": "Facebook Ads: Primary text (125 chars), headline (40 chars), description (30 chars), CTA button",
            "linkedin": "LinkedIn Ads: Headline (70 chars), intro text (150 chars), CTA",
        }

        spec = platform_specs.get(platform, platform_specs["google"])

        prompt = f"""Create {platform} ad copy variations for {product}.

RESEARCH CONTEXT: {report_data.get('summary', '')}
PLATFORM SPEC: {spec}
TONE: {tone}

Generate 5 variations of ad copy, each with:
- Different angle (benefit, fear, curiosity, social proof, urgency)
- All required fields for {platform}
- Character counts noted

Format:
VARIATION 1 - [Angle]:
[fields]

Generate all 5 variations:"""

        from config.settings import settings
        content = await self.llm.generate(prompt, model=settings.FAST_LLM_MODEL)
        state["ad_copy_content"] = content
        state["content_type"] = f"ad_copy_{platform}"
        return state
