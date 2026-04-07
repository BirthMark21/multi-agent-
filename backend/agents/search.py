import asyncio
from agents.base_agent import BaseAgent
from core.interfaces.search_provider import SearchProvider


class SearchAgent(BaseAgent):
    name = "search"

    def __init__(self, llm, redis, search_provider: SearchProvider):
        super().__init__(llm, redis)
        self.search_provider = search_provider

    async def execute(self, state: dict) -> dict:
        queries = state.get("search_queries", [state["query"]])
        depth = state.get("depth", "quick")
        max_per_query = 3 if depth == "quick" else 5

        tasks = [self.search_provider.search(q, max_results=max_per_query) for q in queries]
        results_nested = await asyncio.gather(*tasks)

        # Deduplicate by URL
        seen_urls = set()
        raw_sources = []
        for results in results_nested:
            for r in results:
                if r.url not in seen_urls:
                    seen_urls.add(r.url)
                    raw_sources.append({"url": r.url, "title": r.title, "snippet": r.snippet})

        return {**state, "raw_sources": raw_sources}
