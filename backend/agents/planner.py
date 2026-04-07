import json
from agents.base_agent import BaseAgent


PLANNER_PROMPT = """You are a research planner. Given a research query, break it down into 3-5 focused sub-questions and generate search keywords for each.

Query: {query}
Depth: {depth}

Respond ONLY with valid JSON in this format:
{{
  "sub_questions": ["question1", "question2", ...],
  "search_queries": ["query1", "query2", ...]
}}"""


class PlannerAgent(BaseAgent):
    name = "planner"

    async def execute(self, state: dict) -> dict:
        query = state["query"]
        depth = state.get("depth", "quick")
        max_queries = 3 if depth == "quick" else 8

        prompt = PLANNER_PROMPT.format(query=query, depth=depth)
        response = await self.llm.generate(prompt)

        try:
            plan = json.loads(response)
        except json.JSONDecodeError:
            # Fallback: treat the whole query as one search
            plan = {"sub_questions": [query], "search_queries": [query]}

        return {
            **state,
            "sub_questions": plan["sub_questions"],
            "search_queries": plan["search_queries"][:max_queries],
        }
