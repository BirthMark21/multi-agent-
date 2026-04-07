"""
Newsletter Agent — Production email content.
Uses: ReAct for audience-aware writing + Reflection for polish.
"""
import structlog
from agents.base_agent import BaseAgent
from infrastructure.llm.meta_prompting import MetaPrompter

logger = structlog.get_logger()

NEWSLETTER_EXAMPLES = [
    {
        "input": "Weekly AI news digest",
        "output": """Subject: 🤖 The AI move nobody saw coming (+ 3 tools you need)
Preview: This week changed everything. Here's what it means for you.

Hey [First Name],

Quick question: Did you catch what happened in AI this week?

If not, you missed a lot. Let me break it down in 5 minutes.

---

**🔥 THIS WEEK'S BIG STORY**
[Main story with 2-3 sentences of context]

**Why it matters:** [1 sentence impact statement]

---

**3 TOOLS WORTH YOUR TIME**
1. **[Tool]** — [One-line description]. [Link]
2. **[Tool]** — [One-line description]. [Link]
3. **[Tool]** — [One-line description]. [Link]

---

**💡 INSIGHT OF THE WEEK**
[Actionable insight in 2-3 sentences]

---

Until next week,
[Name]

P.S. [Curiosity-driving postscript]

[Unsubscribe] · [View in browser]"""
    }
]


class NewsletterAgent(BaseAgent):
    name = "newsletter"

    async def execute(self, state: dict) -> dict:
        report_data = state.get("report_data", {})
        tone        = state.get("tone", "professional")
        cta         = state.get("cta", "Read the full report")
        audience    = state.get("audience", "professionals")

        from config.settings import settings
        prompter = MetaPrompter(self.llm)

        # ── ReAct: audience-aware content planning ───────────────────────────
        plan_task = f"""Plan a newsletter for this audience and content.

AUDIENCE: {audience}
TOPIC: {report_data.get('title', '')}
RESEARCH SUMMARY: {report_data.get('summary', '')}
KEY SECTIONS: {[s['heading'] for s in report_data.get('sections', [])[:5]]}
TONE: {tone}
CTA: {cta}

Plan the newsletter structure, subject line options, and key messages."""

        plan = await prompter.generate(
            task=plan_task,
            strategy="react",
            model=settings.CONTENT_LLM_MODEL,
            context=f"You are an email marketing expert. Audience: {audience}",
        )

        # ── Few-Shot: write the newsletter ───────────────────────────────────
        sections_text = "\n".join(
            f"## {s['heading']}\n{s['content'][:300]}" 
            for s in report_data.get('sections', [])[:4]
        )
        
        write_task = f"""Write a complete newsletter following this plan:

{plan}

FULL RESEARCH CONTENT:
{sections_text}

CTA: {cta}"""

        draft = await prompter.generate(
            task=write_task,
            strategy="few_shot",
            model=settings.CONTENT_LLM_MODEL,
            examples=NEWSLETTER_EXAMPLES,
        )

        # ── Reflection: polish for deliverability ────────────────────────────
        polish_task = f"""Polish this newsletter for maximum open rates and engagement:

{draft}

Check:
- Subject line: curiosity gap, personalization, emoji
- Preview text: complements subject, not repetitive
- Opening hook: immediate value
- Formatting: scannable, mobile-friendly
- CTA: clear, single, compelling
- Spam triggers: avoid ALL CAPS, excessive exclamation marks"""

        final = await prompter.generate(
            task=polish_task,
            strategy="reflection",
            model=settings.CONTENT_LLM_MODEL,
        )

        state["newsletter_content"] = final
        state["content_type"]       = "newsletter"
        logger.info("newsletter_written", tone=tone, audience=audience)
        return state
