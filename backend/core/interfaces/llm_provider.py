from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional


class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, prompt: str, model: Optional[str] = None) -> str:
        ...

    @abstractmethod
    async def stream(self, prompt: str, model: Optional[str] = None) -> AsyncIterator[str]:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...

    @abstractmethod
    async def list_models(self) -> list[str]:
        ...
