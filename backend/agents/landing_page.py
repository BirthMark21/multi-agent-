import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class LandingPageAgent(BaseAgent):
    name = "landing_page"

    async def execute(self, state: dict) -> dict:
        report_data = state.get("report_data", {})
        page_type = state.get("page_type", "saas")  # saas, ecommerce, lead_gen
        tone = state.get("tone", "professional")
        product_name = state.get("product_name", "Product")

        prompt = f"""Write high-converting landing page copy for a {page_type} product.

RESEARCH CONTEXT: {report_data.get('summary', '')}
PRODUCT: {product_name}
TONE: {tone}

SECTIONS TO WRITE:
1. Hero: Headline (max 10 words), subheadline (max 20 words), CTA button
2. Problem: 3 pain points the audience faces
3. Solution: How {product_name} solves each pain point
4. Features: 6 key features with icons suggestions and descriptions
5. Social Proof: 3 testimonial templates
6. Pricing: 3-tier pricing table structure
7. FAQ: 5 common questions and answers
8. Final CTA: Urgency-driven closing section

Format as structured markdown with clear section headers.
Generate the complete landing page copy:"""

        from config.settings import settings
        content = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
        state["landing_page_content"] = content
        state["content_type"] = "landing_page"
        return state
