"""
Standalone credibility scorer - can be called outside the critic agent
for re-scoring or batch operations.
"""
from urllib.parse import urlparse
from core.entities.source import Source, ScoringBreakdown

TRUSTED_TLDS = {".edu", ".gov"}
REPUTABLE_DOMAINS = {
    "reuters.com", "bbc.com", "nature.com", "arxiv.org",
    "wikipedia.org", "who.int", "cdc.gov", "nih.gov",
    "theguardian.com", "nytimes.com", "apnews.com",
}


class CredibilityService:
    def score(self, source: Source, all_summaries: list[str] | None = None) -> Source:
        domain = urlparse(source.url).netloc
        scoring = ScoringBreakdown()

        # Domain authority
        if any(domain.endswith(tld) for tld in TRUSTED_TLDS):
            scoring.domain_score = 30.0
        elif any(rd in domain for rd in REPUTABLE_DOMAINS):
            scoring.domain_score = 20.0
        else:
            scoring.domain_score = 10.0

        # Content structure quality
        if len(source.content) > 2000:
            scoring.structure_score = 10.0
        elif len(source.content) > 500:
            scoring.structure_score = 5.0

        # Cross-source agreement (simple keyword overlap)
        if all_summaries:
            keywords = set(source.content_summary.lower().split())
            matches = sum(
                1 for s in all_summaries
                if len(keywords & set(s.lower().split())) > 5
            )
            scoring.cross_source_score = min(20.0, matches * 5.0)

        # Paywall heuristic
        if any(kw in source.content.lower() for kw in ["subscribe to read", "sign in to continue"]):
            scoring.paywall_penalty = 10.0

        source.scoring = scoring
        source.domain = domain
        return source

    def batch_score(self, sources: list[Source]) -> list[Source]:
        summaries = [s.content_summary for s in sources]
        return [self.score(s, summaries) for s in sources]
