from duckduckgo_search import DDGS
from core.interfaces.search_provider import SearchProvider, SearchResult
import structlog

logger = structlog.get_logger()


class DuckDuckGoProvider(SearchProvider):
    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
            return [
                SearchResult(
                    url=r.get("href", ""),
                    title=r.get("title", ""),
                    snippet=r.get("body", ""),
                )
                for r in results
            ]
        except Exception as e:
            logger.error("duckduckgo_search_failed", query=query, error=str(e))
            return []
