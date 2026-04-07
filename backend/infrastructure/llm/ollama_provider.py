import httpx
import asyncio
from typing import AsyncIterator, Optional
import structlog

from core.interfaces.llm_provider import LLMProvider
from core.exceptions import LLMTimeoutException, LLMUnavailableException
from infrastructure.resilience.circuit_breaker import LLMCircuitBreaker

logger = structlog.get_logger()


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str, default_model: str, fallback_model: str):
        self.base_url = base_url
        self.default_model = default_model
        self.fallback_model = fallback_model
        self.max_retries = 3
        self.retry_delay = 1  # seconds
        self.circuit_breaker = LLMCircuitBreaker()

    async def generate(self, prompt: str, model: Optional[str] = None) -> str:
        """Generate response with circuit breaker and retry logic."""
        target_model = model or self.default_model
        
        try:
            # Use circuit breaker for primary model
            return await self.circuit_breaker.call_with_protection(
                self._call, prompt, target_model
            )
        except Exception as e:
            logger.warning(
                "ollama_primary_failed",
                model=target_model,
                error=str(e)
            )
            
            # Try fallback model without circuit breaker
            try:
                logger.info("attempting_fallback_model", fallback_model=self.fallback_model)
                return await self._call(prompt, self.fallback_model)
            except Exception as fallback_error:
                logger.error("ollama_fallback_failed", error=str(fallback_error))
                raise LLMUnavailableException()

    async def _call(self, prompt: str, model: str) -> str:
        """Make actual LLM call with timeout handling."""
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={"model": model, "prompt": prompt, "stream": False},
                    timeout=120.0
                )
                response.raise_for_status()
                return response.json()["response"]
        except asyncio.TimeoutError:
            raise LLMTimeoutException(timeout_seconds=120)
        except httpx.TimeoutException:
            raise LLMTimeoutException(timeout_seconds=120)
        except httpx.ConnectError as e:
            raise LLMUnavailableException()
        except Exception as e:
            logger.error("ollama_call_error", model=model, error=str(e))
            raise

    async def stream(self, prompt: str, model: Optional[str] = None) -> AsyncIterator[str]:
        """Stream response with error handling."""
        target_model = model or self.default_model
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/generate",
                    json={"model": target_model, "prompt": prompt, "stream": True},
                    timeout=120.0
                ) as response:
                    async for line in response.aiter_lines():
                        if line:
                            import json
                            data = json.loads(line)
                            if token := data.get("response"):
                                yield token
        except asyncio.TimeoutError:
            raise LLMTimeoutException(timeout_seconds=120)
        except Exception as e:
            logger.error("ollama_stream_error", model=target_model, error=str(e))
            raise

    async def health_check(self) -> bool:
        """Check if Ollama service is healthy."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                is_healthy = response.status_code == 200
                
                if is_healthy:
                    logger.info("ollama_health_check_passed")
                else:
                    logger.warning("ollama_health_check_failed", status=response.status_code)
                
                return is_healthy
        except Exception as e:
            logger.error("ollama_health_check_error", error=str(e))
            return False

    async def list_models(self) -> list[str]:
        """List available models."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                models = [m["name"] for m in response.json().get("models", [])]
                logger.info("ollama_models_listed", count=len(models))
                return models
        except Exception as e:
            logger.error("ollama_list_models_error", error=str(e))
            return []
    


