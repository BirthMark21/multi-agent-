"""Abstract agent interface for decoupling from LangGraph."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional
from uuid import UUID


@dataclass
class AgentContext:
    """Context passed to agents - framework agnostic."""
    task_id: str
    query: str
    depth: str
    model: str
    data: dict[str, Any]  # Additional data from previous agents


@dataclass
class AgentResult:
    """Result returned by agents - framework agnostic."""
    data: dict[str, Any]
    error: Optional[str] = None


class Agent(ABC):
    """Abstract agent interface independent of orchestration framework."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Agent name for logging and tracking."""
        pass
    
    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute agent logic.
        
        Args:
            context: Input context with query, data from previous agents
            
        Returns:
            AgentResult with output data or error
        """
        pass
