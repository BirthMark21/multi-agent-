from typing import TypedDict, Optional


class ResearchState(TypedDict, total=False):
    task_id: str
    query: str
    depth: str
    model: str

    # Planner outputs
    sub_questions: list[str]
    search_queries: list[str]

    # Search outputs
    raw_sources: list[dict]

    # Scraper outputs
    scraped_sources: list[dict]

    # Analyst outputs
    analyzed_sources: list[dict]

    # Critic outputs
    scored_sources: list[dict]
    contradictions: list[dict]
    consensus_facts: list[str]

    # Writer outputs
    report_data: dict
    top_sources: list[dict]

    # Control
    error: Optional[str]
