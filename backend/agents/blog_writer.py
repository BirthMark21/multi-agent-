"""
Blog Writer Agent — Production-grade SEO blog generation.
Uses: Tree-of-Thought for structure planning + Reflection for quality refinement.
"""
import structlog
from agents.base_agent import BaseAgent
from infrastructure.llm.meta_prompting import MetaPrompter

logger = structlog.get_logger()

# ── Few-shot examples for blog structure ────────────────────────────────────
BLOG_EXAMPLES = [
    {
        "input": "Write a blog about AI in healthcare",
        "output": """# How AI Is Revolutionizing Healthcare in 2025

**Hook:** Every 11 seconds, a patient dies from a preventable medical error. AI is changing that.

## The Problem With Traditional Diagnosis
...

## 5 Ways AI Is Transforming Patient Care
1. Early disease detection...

## Real-World Results
...

## What This Means for You
...

**CTA:** Subscribe to our newsletter for weekly AI healthcare updates."""
    },
    {
        "input": "Write a blog about remote work productivity",
        "output": """# The Remote Work Productivity Playbook: What 10,000 Workers Taught Us

**Hook:** Remote workers are 13% more productive — but only if they avoid these 7 traps.

## Why Most Remote Work Advice Is Wrong
...

## The Science-Backed Framework
...

## Implementation Guide
...

**CTA:** Download our free remote work toolkit."""
    }
]


class BlogWriterAgent(BaseAgent):
    name = "blog_writer"

    async def execute(self, state: dict) -> dict:
        report_data   = state.get("report_data", {})
        tone          = state.get("tone", "professional")
        target_length = state.get("target_length", 2000)
        keywords      = state.get("keywords", [])
        brand_voice   = state.get("brand_voice_samples", [])

        from config.settings import settings
        prompter = MetaPrompter(self.llm)

        # ── Phase 1: Tree-of-Thought for structure planning ──────────────────
        structure_task = self._build_structure_task(report_data, tone, target_length, keywords)
        structure = await prompter.generate(
            task=structure_task,
            strategy="tree_of_thought",
            model=settings.CONTENT_LLM_MODEL,
            context=f"You are an expert SEO content strategist. Tone: {tone}",
        )

        # ── Phase 2: Few-shot for content generation ─────────────────────────
        content_task = self._build_content_task(report_data, structure, tone, target_length, keywords)
        draft = await prompter.generate(
            task=content_task,
            strategy="few_shot",
            model=settings.CONTENT_LLM_MODEL,
            examples=BLOG_EXAMPLES,
            context=self._build_brand_context(brand_voice),
        )

        # ── Phase 3: Reflection for quality refinement ───────────────────────
        refine_task = f"""Refine this blog post for maximum quality:

REQUIREMENTS:
- Target length: {target_length} words
- Tone: {tone}
- Keywords to include naturally: {', '.join(keywords) if keywords else 'N/A'}
- Must have: compelling hook, clear headings, actionable takeaways, strong CTA
- SEO: meta description, keyword density 1-2%, internal linking suggestions

DRAFT:
{draft}"""

        final = await prompter.generate(
            task=refine_task,
            strategy="reflection",
            model=settings.CONTENT_LLM_MODEL,
        )

        state["blog_content"] = final
        state["content_type"] = "blog"
        logger.info("blog_written", words=len(final.split()), tone=tone)
        return state

    def _build_structure_task(self, report_data, tone, length, keywords):
        sections = report_data.get("sections", [])
        key_points = "\n".join(f"- {s['heading']}: {s['content'][:150]}" for s in sections[:6])
        return f"""Plan the optimal structure for a {length}-word {tone} blog post.

TOPIC: {report_data.get('title', '')}
RESEARCH SUMMARY: {report_data.get('summary', '')}
KEY RESEARCH POINTS:
{key_points}
TARGET KEYWORDS: {', '.join(keywords) if keywords else 'N/A'}

Design 3 different structural approaches (listicle, narrative, how-to) and select the best one."""

    def _build_content_task(self, report_data, structure, tone, length, keywords):
        sections = report_data.get("sections", [])
        full_content = "\n\n".join(
            f"## {s['heading']}\n{s['content']}" for s in sections
        )
        return f"""Write a complete {length}-word {tone} blog post following this structure:

{structure}

FULL RESEARCH CONTENT:
{full_content[:4000]}

KEYWORDS TO INCLUDE: {', '.join(keywords) if keywords else 'N/A'}

Write the complete blog post in markdown:"""

    def _build_brand_context(self, brand_voice_samples):
        if not brand_voice_samples:
            return "You are an expert content writer producing high-quality, engaging blog posts."
        samples = "\n---\n".join(brand_voice_samples[:2])
        return f"""You are an expert content writer. Match this brand voice:

BRAND VOICE SAMPLES:
{samples}"""
