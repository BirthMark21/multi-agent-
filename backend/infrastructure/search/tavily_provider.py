from tavily import TavilyClient
from core.interfaces.search_provider import SearchProvider, SearchResult
import structlog

logger = structlog.get_logger()


class TavilyProvider(SearchProvider):
    def __init__(self, api_key: str):
        self.client = TavilyClient(api_key=api_key)

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        try:
            response = self.client.search(query=query, max_results=max_results)
            return [
                SearchResult(
                    url=r.get("url", ""),
                    title=r.get("title", ""),
                    snippet=r.get("content", ""),
                )
                for r in response.get("results", [])
            ]
        except Exception as e:
            logger.error("tavily_search_failed", query=query, error=str(e))
            return []
