from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class ScoringBreakdown:
    domain_score: float = 0.0
    cross_source_score: float = 0.0
    recency_score: float = 0.0
    structure_score: float = 0.0
    attribution_score: float = 0.0
    contradiction_penalty: float = 0.0
    paywall_penalty: float = 0.0

    @property
    def total(self) -> float:
        return max(
            0.0,
            self.domain_score
            + self.cross_source_score
            + self.recency_score
            + self.structure_score
            + self.attribution_score
            - self.contradiction_penalty
            - self.paywall_penalty,
        )


@dataclass
class Source:
    url: str
    title: str
    content: str
    id: UUID = field(default_factory=uuid4)
    domain: str = ""
    content_summary: str = ""
    scoring: ScoringBreakdown = field(default_factory=ScoringBreakdown)

    @property
    def credibility_score(self) -> float:
        return self.scoring.total
