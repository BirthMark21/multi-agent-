"""
Social Media Agent — Production-grade multi-platform content.
Uses: Self-Consistency for viral hooks + Few-Shot for platform formats.
"""
import structlog
from agents.base_agent import BaseAgent
from infrastructure.llm.meta_prompting import MetaPrompter

logger = structlog.get_logger()

PLATFORM_SPECS = {
    "twitter": {
        "max_chars": 280, "max_tweets": 10,
        "format": "Thread of max 10 tweets. Tweet 1 = hook (🧵). Number each tweet N/10.",
        "examples": [
            {
                "input": "AI is changing software development",
                "output": "1/8 AI wrote 40% of GitHub code last year. Here's what that means for developers 🧵\n\n2/8 The fear: AI will replace programmers...\n\n8/8 The future belongs to developers who use AI as a force multiplier. Start today."
            }
        ]
    },
    "linkedin": {
        "max_chars": 3000,
        "format": "Professional post. Hook line, 3-5 insights, lesson, CTA. Use line breaks for readability.",
        "examples": [
            {
                "input": "Lessons from scaling a startup",
                "output": "I made 7 mistakes scaling from 0 to $10M ARR.\n\nHere's what I wish I knew:\n\n1. Hire for culture first...\n\nThe lesson: Systems beat hustle every time.\n\nWhat's your biggest scaling lesson? Drop it below 👇"
            }
        ]
    },
    "instagram": {
        "max_chars": 2200,
        "format": "Caption with hook, value, story, 5-10 relevant hashtags. Emojis for visual breaks.",
        "examples": [
            {
                "input": "Morning routine for productivity",
                "output": "Your morning routine is making or breaking your day 🌅\n\nHere's the 5-step routine that changed everything:\n\n✅ 5am wake up...\n\n#productivity #morningroutine #success"
            }
        ]
    },
    "facebook": {
        "max_chars": 1000,
        "format": "Conversational post. Question hook, story, insight, engagement question.",
        "examples": []
    },
}


class SocialMediaAgent(BaseAgent):
    name = "social_media"

    async def execute(self, state: dict) -> dict:
        platform = state.get("platform", "twitter")
        tone     = state.get("tone", "casual")
        source   = state.get("blog_content") or state.get("report_data", {})

        from config.settings import settings
        prompter = MetaPrompter(self.llm)
        spec     = PLATFORM_SPECS.get(platform, PLATFORM_SPECS["twitter"])

        # ── Phase 1: Self-Consistency for viral hook ─────────────────────────
        hook_task = self._build_hook_task(source, platform, tone)
        hook = await prompter.generate(
            task=hook_task,
            strategy="self_consistency",
            model=settings.FAST_LLM_MODEL,
            context=f"You are a viral {platform} content creator. Tone: {tone}",
        )

        # ── Phase 2: Few-Shot for full post ──────────────────────────────────
        post_task = self._build_post_task(source, platform, tone, spec, hook)
        post = await prompter.generate(
            task=post_task,
            strategy="few_shot",
            model=settings.FAST_LLM_MODEL,
            examples=spec.get("examples", []),
            context=f"Platform: {platform}. Format: {spec['format']}",
        )

        state["social_content"] = post
        state["content_type"]   = f"social_{platform}"
        logger.info("social_content_created", platform=platform, chars=len(post))
        return state

    def _build_hook_task(self, source, platform, tone):
        if isinstance(source, dict):
            topic = source.get("title", "")
            summary = source.get("summary", "")[:300]
        else:
            topic = "Content"
            summary = str(source)[:300]

        return f"""Generate the most compelling opening hook for a {platform} post about:

TOPIC: {topic}
SUMMARY: {summary}
TONE: {tone}

The hook must make people stop scrolling. Generate 5 options and pick the best one.
Return ONLY the winning hook text."""

    def _build_post_task(self, source, platform, tone, spec, hook):
        if isinstance(source, dict):
            content = f"Title: {source.get('title', '')}\n{source.get('summary', '')}"
            for s in source.get("sections", [])[:3]:
                content += f"\n\n{s['heading']}: {s['content'][:200]}"
        else:
            content = str(source)[:1500]

        return f"""Write a complete {platform} post using this hook:

HOOK: {hook}

SOURCE CONTENT:
{content}

FORMAT REQUIREMENTS: {spec['format']}
MAX LENGTH: {spec['max_chars']} characters
TONE: {tone}

Write the complete post:"""
