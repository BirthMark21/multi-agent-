import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class ImageGeneratorAgent(BaseAgent):
    name = "image_generator"

    async def execute(self, state: dict) -> dict:
        content = state.get("blog_content") or state.get("report_data", {}).get("summary", "")
        title = state.get("title") or state.get("report_data", {}).get("title", "")
        image_type = state.get("image_type", "featured_image")
        platform = state.get("platform", "blog")

        # Generate prompt via LLM
        prompt_gen = f"""Create a Stable Diffusion image prompt for this content.

TITLE: {title}
CONTENT SUMMARY: {content[:300]}
IMAGE TYPE: {image_type}
PLATFORM: {platform}

Requirements:
- Descriptive, visual prompt (max 100 words)
- Style: professional, modern, clean
- No text in image
- Suitable for {platform}

Return ONLY the image prompt, nothing else:"""

        from config.settings import settings
        image_prompt = await self.llm.generate(prompt_gen, model=settings.FAST_LLM_MODEL)
        image_prompt = image_prompt.strip()

        # Generate the image
        from services.image_generator_service import ImageGeneratorService
        svc = ImageGeneratorService()

        if image_type == "thumbnail":
            image_path = await svc.generate_thumbnail(image_prompt)
        elif image_type == "social_image":
            image_path = await svc.generate_social_image(image_prompt, platform)
        else:
            image_path = await svc.generate_featured_image(image_prompt)

        state["generated_image_path"] = image_path
        state["generated_image_prompt"] = image_prompt
        return state
