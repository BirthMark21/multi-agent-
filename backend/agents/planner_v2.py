"""Refactored Planner agent using framework-agnostic interface."""
import json
import structlog

from core.interfaces.agent import Agent, AgentContext, AgentResult
from core.interfaces.llm_provider import LLMProvider

logger = structlog.get_logger()


PLANNER_PROMPT = """You are a research planner. Given a research query, break it down into 3-5 focused sub-questions and generate search keywords for each.

Query: {query}
Depth: {depth}

Respond ONLY with valid JSON in this format:
{{
  "sub_questions": ["question1", "question2", ...],
  "search_queries": ["query1", "query2", ...]
}}"""


class PlannerAgentV2(Agent):
    """Planner agent - framework agnostic implementation."""
    
    def __init__(self, llm: LLMProvider):
        self.llm = llm
    
    @property
    def name(self) -> str:
        return "planner"
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Plan research by breaking query into sub-questions and search queries."""
        try:
            max_queries = 3 if context.depth == "quick" else 8
            
            prompt = PLANNER_PROMPT.format(
                query=context.query,
                depth=context.depth
            )
            
            response = await self.llm.generate(prompt)
            
            try:
                plan = json.loads(response)
            except json.JSONDecodeError:
                logger.warning("planner_json_parse_failed", response=response[:200])
                # Fallback: treat the whole query as one search
                plan = {
                    "sub_questions": [context.query],
                    "search_queries": [context.query]
                }
            
            return AgentResult(
                data={
                    "sub_questions": plan.get("sub_questions", [context.query]),
                    "search_queries": plan.get("search_queries", [context.query])[:max_queries],
                }
            )
            
        except Exception as e:
            logger.error("planner_execution_failed", error=str(e))
            return AgentResult(
                data={},
                error=f"Planner failed: {str(e)}"
            )
