import json
from agents.base_agent import BaseAgent

WRITER_PROMPT = """You are a research writer. Write a structured research report based on the analyzed sources.

Query: {query}
Consensus Facts: {consensus_facts}
Sources Summary:
{sources_summary}

Write a comprehensive report with:
1. An executive summary
2. 3-5 detailed sections with headings
3. Each claim must reference a source URL

Respond ONLY with valid JSON:
{{
  "title": "Report title",
  "summary": "Executive summary (2-3 sentences)",
  "sections": [
    {{
      "heading": "Section heading",
      "content": "Detailed content with inline citations like [source_url]",
      "source_urls": ["url1", "url2"]
    }}
  ]
}}"""


class WriterAgent(BaseAgent):
    name = "writer"

    async def execute(self, state: dict) -> dict:
        query = state["query"]
        scored_sources = state.get("scored_sources", [])
        consensus_facts = state.get("consensus_facts", [])

        # Sort by credibility, take top sources
        top_sources = sorted(scored_sources, key=lambda s: s.get("credibility_score", 0), reverse=True)[:10]

        sources_summary = "\n".join(
            f"[{s['url']}] (score: {s.get('credibility_score', 0):.1f}): "
            f"{s.get('analysis', {}).get('summary', s.get('snippet', ''))}"
            for s in top_sources
        )

        prompt = WRITER_PROMPT.format(
            query=query,
            consensus_facts=json.dumps(consensus_facts),
            sources_summary=sources_summary[:5000],
        )

        response = await self.llm.generate(prompt)
        try:
            report_data = json.loads(response)
        except json.JSONDecodeError:
            report_data = {
                "title": f"Research Report: {query}",
                "summary": response[:500],
                "sections": [],
            }

        return {**state, "report_data": report_data, "top_sources": top_sources}
