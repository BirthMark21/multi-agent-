import asyncio
import httpx
from bs4 import BeautifulSoup
from agents.base_agent import BaseAgent
import structlog

logger = structlog.get_logger()

MAX_CONTENT_LENGTH = 5000  # chars per page


class ScraperAgent(BaseAgent):
    name = "scraper"

    async def execute(self, state: dict) -> dict:
        raw_sources = state.get("raw_sources", [])
        tasks = [self._scrape(s) for s in raw_sources]
        scraped = await asyncio.gather(*tasks)
        # Filter out failed scrapes
        sources = [s for s in scraped if s.get("content")]
        return {**state, "scraped_sources": sources}

    async def _scrape(self, source: dict) -> dict:
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(source["url"])
                if response.status_code != 200:
                    return {**source, "content": ""}
                soup = BeautifulSoup(response.text, "html.parser")
                # Remove noise
                for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                    tag.decompose()
                text = soup.get_text(separator=" ", strip=True)
                return {**source, "content": text[:MAX_CONTENT_LENGTH]}
        except Exception as e:
            logger.warning("scrape_failed", url=source["url"], error=str(e))
            return {**source, "content": source.get("snippet", "")}
