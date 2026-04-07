"""Repurposing agents: blog-to-thread, research-to-carousel, video-to-article, long-to-short."""
import structlog
from agents.base_agent import BaseAgent

logger = structlog.get_logger()


class BlogToThreadAgent(BaseAgent):
    name = "blog_to_thread"

    async def execute(self, state: dict) -> dict:
        blog_content = state.get("blog_content", "")
        max_tweets = state.get("max_tweets", 10)

        prompt = f"""Convert this blog post into a Twitter/X thread.

BLOG POST:
{blog_content[:4000]}

RULES:
- Max {max_tweets} tweets
- Each tweet max 280 characters
- Tweet 1: Hook that makes people want to read on (include thread indicator 🧵)
- Tweets 2-N: One key insight per tweet, numbered (2/{max_tweets})
- Last tweet: Summary + CTA to read full article
- Use line breaks for readability
- Include relevant emojis sparingly

Format:
Tweet 1/N:
[content]

Tweet 2/N:
[content]

Generate the complete thread:"""

        from config.settings import settings
        thread = await self.llm.generate(prompt, model=settings.FAST_LLM_MODEL)
        state["thread_content"] = thread
        state["content_type"] = "twitter_thread"
        return state


class ResearchToCarouselAgent(BaseAgent):
    name = "research_to_carousel"

    async def execute(self, state: dict) -> dict:
        report_data = state.get("report_data", {})
        platform = state.get("platform", "linkedin")
        slide_count = state.get("slide_count", 10)

        sections_text = "\n".join([
            f"- {s['heading']}: {s['content'][:200]}"
            for s in report_data.get("sections", [])
        ])

        prompt = f"""Create a {platform} carousel post from this research.

TITLE: {report_data.get('title', '')}
KEY POINTS:
{sections_text}

REQUIREMENTS:
- {slide_count} slides
- Slide 1: Hook/title slide (bold statement)
- Slides 2-{slide_count-1}: One insight per slide (headline + 2-3 bullet points)
- Last slide: Summary + follow CTA
- Each slide: max 150 characters of text
- Suggest background color/visual for each slide

Format:
SLIDE 1 - HOOK:
Headline: ...
Visual: ...

SLIDE 2:
Headline: ...
Bullets: ...
Visual: ...

Generate all {slide_count} slides:"""

        from config.settings import settings
        carousel = await self.llm.generate(prompt, model=settings.FAST_LLM_MODEL)
        state["carousel_content"] = carousel
        state["content_type"] = f"{platform}_carousel"
        return state


class VideoToArticleAgent(BaseAgent):
    name = "video_to_article"

    async def execute(self, state: dict) -> dict:
        transcript = state.get("transcript", "")
        tone = state.get("tone", "professional")

        prompt = f"""Convert this video transcript into a well-structured blog article.

TRANSCRIPT:
{transcript[:5000]}

REQUIREMENTS:
- Tone: {tone}
- Add proper introduction and conclusion
- Organize into logical sections with H2/H3 headings
- Remove filler words (um, uh, you know)
- Fix grammar and sentence structure
- Add transition sentences between sections
- Target 1000-1500 words
- Include key quotes from the transcript

Generate the complete article:"""

        from config.settings import settings
        article = await self.llm.generate(prompt, model=settings.CONTENT_LLM_MODEL)
        state["blog_content"] = article
        state["content_type"] = "blog"
        return state


class LongToShortAgent(BaseAgent):
    name = "long_to_short"

    async def execute(self, state: dict) -> dict:
        content = state.get("blog_content", "")
        target_format = state.get("target_format", "summary")  # summary, excerpt, tldr
        target_length = state.get("target_length", 200)

        format_instructions = {
            "summary": f"Write a {target_length}-word summary covering all main points",
            "excerpt": f"Write a compelling {target_length}-word excerpt for the introduction",
            "tldr": "Write a TL;DR in 3-5 bullet points",
        }

        instruction = format_instructions.get(target_format, format_instructions["summary"])

        prompt = f"""{instruction} of this content.

CONTENT:
{content[:5000]}

Return only the {target_format}, nothing else:"""

        from config.settings import settings
        shortened = await self.llm.generate(prompt, model=settings.FAST_LLM_MODEL)
        state["shortened_content"] = shortened
        state["content_type"] = target_format
        return state
