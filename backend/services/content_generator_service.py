import structlog
from typing import Dict, Optional
from uuid import UUID

from agents.blog_writer import BlogWriterAgent
from agents.social_media import SocialMediaAgent
from agents.video_script import VideoScriptAgent
from agents.newsletter import NewsletterAgent
from agents.presentation import PresentationAgent
from agents.landing_page import LandingPageAgent
from agents.ad_copy import AdCopyAgent
from agents.seo_agent import SEOAgent
from agents.readability_agent import ReadabilityAgent
from agents.tone_adjuster import ToneAdjusterAgent
from core.interfaces.llm_provider import LLMProvider
from infrastructure.cache.redis_client import RedisClient

logger = structlog.get_logger()


class ContentGeneratorService:
    """Orchestrate content generation across multiple formats."""

    def __init__(self, llm: LLMProvider, redis: RedisClient):
        self.llm = llm
        self.redis = redis
        self.blog_writer = BlogWriterAgent(llm, redis)
        self.social_media = SocialMediaAgent(llm, redis)
        self.video_script = VideoScriptAgent(llm, redis)
        self.newsletter = NewsletterAgent(llm, redis)
        self.presentation = PresentationAgent(llm, redis)
        self.landing_page = LandingPageAgent(llm, redis)
        self.ad_copy = AdCopyAgent(llm, redis)
        self.seo_agent = SEOAgent(llm, redis)
        self.readability_agent = ReadabilityAgent(llm, redis)
        self.tone_adjuster = ToneAdjusterAgent(llm, redis)

    async def generate(
        self,
        format: str,
        report_data: Dict,
        tone: str = "professional",
        options: Optional[Dict] = None,
    ) -> str:
        """Unified generation entry point for all formats."""
        options = options or {}
        state = {"report_data": report_data, "tone": tone, **options}

        dispatch = {
            "blog": self._gen_blog,
            "social_twitter": lambda s: self._gen_social(s, "twitter"),
            "social_linkedin": lambda s: self._gen_social(s, "linkedin"),
            "social_instagram": lambda s: self._gen_social(s, "instagram"),
            "social_facebook": lambda s: self._gen_social(s, "facebook"),
            "video_script": self._gen_video,
            "newsletter": self._gen_newsletter,
            "presentation": self._gen_presentation,
            "landing_page": self._gen_landing_page,
            "ad_copy_google": lambda s: self._gen_ad_copy(s, "google"),
            "ad_copy_facebook": lambda s: self._gen_ad_copy(s, "facebook"),
            "ad_copy_linkedin": lambda s: self._gen_ad_copy(s, "linkedin"),
        }

        handler = dispatch.get(format)
        if not handler:
            raise ValueError(f"Unsupported format: {format}")

        return await handler(state)

    async def _gen_blog(self, state: dict) -> str:
        result = await self.blog_writer.execute(state)
        # Optionally run SEO + readability pass
        state["blog_content"] = result.get("blog_content", "")
        seo_result = await self.seo_agent.execute(state)
        return seo_result.get("blog_content") or result.get("blog_content", "")

    async def _gen_social(self, state: dict, platform: str) -> str:
        state["platform"] = platform
        result = await self.social_media.execute(state)
        return result.get("social_content", "")

    async def _gen_video(self, state: dict) -> str:
        result = await self.video_script.execute(state)
        return result.get("video_script", "")

    async def _gen_newsletter(self, state: dict) -> str:
        result = await self.newsletter.execute(state)
        return result.get("newsletter_content", "")

    async def _gen_presentation(self, state: dict) -> str:
        result = await self.presentation.execute(state)
        return result.get("presentation_content", "")

    async def _gen_landing_page(self, state: dict) -> str:
        result = await self.landing_page.execute(state)
        return result.get("landing_page_content", "")

    async def _gen_ad_copy(self, state: dict, platform: str) -> str:
        state["ad_platform"] = platform
        result = await self.ad_copy.execute(state)
        return result.get("ad_copy_content", "")

    async def generate_blog(self, report_data: Dict, tone: str = "professional",
                            target_length: int = 2000, keywords: list = None) -> str:
        state = {
            "report_data": report_data,
            "tone": tone,
            "target_length": target_length,
            "keywords": keywords or [],
        }
        return await self._gen_blog(state)

    async def generate_social(self, content_source: any, platform: str = "twitter",
                              tone: str = "casual") -> str:
        state = {
            "blog_content": content_source if isinstance(content_source, str) else None,
            "report_data": content_source if isinstance(content_source, dict) else {},
            "platform": platform,
            "tone": tone,
        }
        result = await self.social_media.execute(state)
        return result.get("social_content", "")

    async def generate_video_script(self, report_data: Dict, video_length: int = 10,
                                    tone: str = "engaging") -> str:
        state = {"report_data": report_data, "video_length": video_length, "tone": tone}
        result = await self.video_script.execute(state)
        return result.get("video_script", "")

    async def repurpose_content(self, source_content: str, source_format: str,
                                target_format: str, tone: str = "professional") -> str:
        prompt = f"""Repurpose this {source_format} content into {target_format} format.

SOURCE CONTENT:
{source_content}

TARGET FORMAT: {target_format}
TONE: {tone}

Generate the repurposed content:"""
        from config.settings import settings
        model = settings.FAST_LLM_MODEL if target_format in ["social", "tweet"] else settings.CONTENT_LLM_MODEL
        return await self.llm.generate(prompt, model=model)
