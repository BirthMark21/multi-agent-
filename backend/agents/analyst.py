import json
from agents.base_agent import BaseAgent

ANALYST_PROMPT = """You are a research analyst. Analyze the following source content and extract key facts relevant to the research query.

Research Query: {query}
Source URL: {url}
Source Title: {title}
Content: {content}

Respond ONLY with valid JSON:
{{
  "key_facts": ["fact1", "fact2", ...],
  "summary": "2-3 sentence summary",
  "relevance_score": 0.0-1.0
}}"""


class AnalystAgent(BaseAgent):
    name = "analyst"

    async def execute(self, state: dict) -> dict:
        query = state["query"]
        sources = state.get("scraped_sources", [])
        analyzed = []

        for source in sources:
            if await self._is_cancelled(state["task_id"]):
                break
            prompt = ANALYST_PROMPT.format(
                query=query,
                url=source["url"],
                title=source.get("title", ""),
                content=source.get("content", "")[:3000],
            )
            response = await self.llm.generate(prompt)
            try:
                analysis = json.loads(response)
            except json.JSONDecodeError:
                analysis = {"key_facts": [], "summary": response[:300], "relevance_score": 0.5}

            analyzed.append({**source, "analysis": analysis})

        return {**state, "analyzed_sources": analyzed}
