"""
SEO Agent — Production-grade SEO analysis and optimization.
Uses: Multi-Step for comprehensive analysis + Socratic for gap identification.
"""
import structlog
from agents.base_agent import BaseAgent
from infrastructure.llm.meta_prompting import MetaPrompter

logger = structlog.get_logger()


class SEOAgent(BaseAgent):
    name = "seo_agent"

    async def execute(self, state: dict) -> dict:
        content  = state.get("blog_content", "")
        title    = state.get("title", "")
        keywords = state.get("keywords", [])

        from config.settings import settings
        from services.seo_analyzer_service import SEOAnalyzerService

        # ── Quantitative analysis ────────────────────────────────────────────
        seo_svc  = SEOAnalyzerService()
        analysis = seo_svc.analyze(content, title)

        prompter = MetaPrompter(self.llm)

        # ── Multi-Step: comprehensive SEO audit ──────────────────────────────
        audit_task = f"""Perform a comprehensive SEO audit of this content.

TITLE: {title}
WORD COUNT: {analysis.get('word_count', 0)}
FLESCH SCORE: {analysis.get('readability_score', {}).get('flesch_reading_ease', 0):.1f}
GRADE LEVEL: {analysis.get('readability_score', {}).get('flesch_kincaid_grade', 0):.1f}
HEADINGS: {analysis.get('heading_structure', {})}
TOP KEYWORDS: {[k['keyword'] for k in analysis.get('keywords', [])[:10]]}
TARGET KEYWORDS: {keywords}

CONTENT EXCERPT:
{content[:1500]}

Audit these dimensions:
1. Keyword optimization (density, placement, LSI keywords)
2. Content structure (headings, paragraphs, lists)
3. Readability (grade level, sentence length, passive voice)
4. E-E-A-T signals (expertise, experience, authority, trust)
5. Internal/external linking opportunities"""

        audit = await prompter.generate(
            task=audit_task,
            strategy="multi_step",
            model=settings.FAST_LLM_MODEL,
            context="You are a senior SEO specialist with 10+ years experience.",
        )

        # ── Socratic: identify hidden gaps ───────────────────────────────────
        gaps_task = f"""What SEO opportunities is this content missing?

CONTENT TITLE: {title}
CURRENT KEYWORDS: {[k['keyword'] for k in analysis.get('keywords', [])[:5]]}
AUDIT FINDINGS: {audit[:500]}

Ask and answer 5 probing questions to uncover hidden SEO gaps."""

        gaps = await prompter.generate(
            task=gaps_task,
            strategy="socratic",
            model=settings.FAST_LLM_MODEL,
        )

        # ── Generate optimized meta description ──────────────────────────────
        meta_task = f"""Write 3 SEO-optimized meta descriptions for:

TITLE: {title}
PRIMARY KEYWORD: {keywords[0] if keywords else analysis.get('keywords', [{}])[0].get('keyword', '')}
CONTENT SUMMARY: {content[:300]}

Rules: 150-160 chars, include primary keyword, compelling CTA, no clickbait.
Return the best one only."""

        meta_desc = await prompter.generate(
            task=meta_task,
            strategy="self_consistency",
            model=settings.FAST_LLM_MODEL,
        )

        state["seo_analysis"]    = analysis
        state["seo_audit"]       = audit
        state["seo_gaps"]        = gaps
        state["meta_description"] = meta_desc.strip()[:160]
        logger.info("seo_analysis_complete", word_count=analysis.get("word_count", 0))
        return state
