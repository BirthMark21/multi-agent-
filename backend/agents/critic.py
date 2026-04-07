import json
from urllib.parse import urlparse
from datetime import datetime
from agents.base_agent import BaseAgent
from core.entities.source import Source, ScoringBreakdown

TRUSTED_DOMAINS = {".edu", ".gov"}
REPUTABLE_DOMAINS = {"reuters.com", "bbc.com", "nature.com", "arxiv.org", "wikipedia.org"}

CONTRADICTION_PROMPT = """You are a fact-checker. Given these summaries from different sources about "{query}", identify any contradictions.

Summaries:
{summaries}

Respond ONLY with valid JSON:
{{
  "contradictions": [
    {{"claim_a": "...", "claim_b": "...", "source_a": "url", "source_b": "url"}}
  ],
  "consensus_facts": ["fact1", "fact2", ...]
}}"""


class CriticAgent(BaseAgent):
    name = "critic"

    async def execute(self, state: dict) -> dict:
        query = state["query"]
        analyzed = state.get("analyzed_sources", [])

        # Score each source
        scored_sources = [self._score_source(s) for s in analyzed]

        # Detect contradictions
        summaries = "\n".join(
            f"[{s['url']}]: {s['analysis'].get('summary', '')}"
            for s in analyzed if s.get("analysis")
        )
        contradiction_result = {"contradictions": [], "consensus_facts": []}
        if summaries:
            prompt = CONTRADICTION_PROMPT.format(query=query, summaries=summaries[:4000])
            response = await self.llm.generate(prompt)
            try:
                contradiction_result = json.loads(response)
            except json.JSONDecodeError:
                pass

        # Apply contradiction penalty
        contradicted_urls = {
            c["source_a"] for c in contradiction_result["contradictions"]
        } | {c["source_b"] for c in contradiction_result["contradictions"]}

        for s in scored_sources:
            if s["url"] in contradicted_urls:
                s["scoring"]["contradiction_penalty"] = 30.0

        return {
            **state,
            "scored_sources": scored_sources,
            "contradictions": contradiction_result["contradictions"],
            "consensus_facts": contradiction_result["consensus_facts"],
        }

    def _score_source(self, source: dict) -> dict:
        url = source.get("url", "")
        domain = urlparse(url).netloc
        scoring = ScoringBreakdown()

        # Domain scoring
        if any(domain.endswith(td) for td in TRUSTED_DOMAINS):
            scoring.domain_score = 30.0
        elif any(rd in domain for rd in REPUTABLE_DOMAINS):
            scoring.domain_score = 20.0
        else:
            scoring.domain_score = 10.0

        # Content structure
        content = source.get("content", "")
        if len(content) > 1000:
            scoring.structure_score = 10.0

        # Relevance as proxy for cross-source agreement
        relevance = source.get("analysis", {}).get("relevance_score", 0.5)
        scoring.cross_source_score = relevance * 20.0

        return {
            **source,
            "domain": domain,
            "credibility_score": scoring.total,
            "scoring": {
                "domain_score": scoring.domain_score,
                "cross_source_score": scoring.cross_source_score,
                "structure_score": scoring.structure_score,
                "contradiction_penalty": scoring.contradiction_penalty,
            },
        }
