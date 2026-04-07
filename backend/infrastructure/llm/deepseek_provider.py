import httpx
import asyncio
from typing import AsyncIterator, Optional
import structlog

from core.interfaces.llm_provider import LLMProvider
from core.exceptions import LLMTimeoutException, LLMUnavailableException

logger = structlog.get_logger()


class DeepSeekProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "deepseek-chat"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.deepseek.com/v1"
        self.max_retries = 3
        self.retry_delay = 1

    async def generate(self, prompt: str, model: Optional[str] = None) -> str:
        """Generate response using DeepSeek API."""
        target_model = model or self.model
        
        for attempt in range(self.max_retries):
            try:
                return await self._call(prompt, target_model)
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    wait_time = self.retry_delay * (3 ** attempt)
                    logger.warning(
                        "deepseek_rate_limited",
                        model=target_model,
                        attempt=attempt + 1,
                        wait_seconds=wait_time
                    )
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(wait_time)
                    else:
                        raise LLMUnavailableException(f"Rate limited by DeepSeek. Please wait a moment and try again.")
                else:
                    logger.warning(
                        "deepseek_call_failed",
                        model=target_model,
                        attempt=attempt + 1,
                        status_code=e.response.status_code,
                        error=str(e)
                    )
                    if attempt < self.max_retries - 1:
                        wait_time = self.retry_delay * (2 ** attempt)
                        await asyncio.sleep(wait_time)
                    else:
                        raise LLMUnavailableException(f"DeepSeek API error: {e.response.status_code}")
            except Exception as e:
                logger.warning(
                    "deepseek_call_failed",
                    model=target_model,
                    attempt=attempt + 1,
                    error=str(e)
                )
                
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay * (2 ** attempt)
                    await asyncio.sleep(wait_time)
                else:
                    raise LLMUnavailableException()

    async def _call(self, prompt: str, model: str) -> str:
        """Make actual API call."""
        import time
        start_time = time.time()
        
        try:
            logger.info("deepseek_api_call_starting", model=model, prompt_length=len(prompt))
            
            async with httpx.AsyncClient(timeout=120.0) as client:
                api_start = time.time()
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=120.0
                )
                api_duration = time.time() - api_start
                logger.info("deepseek_api_call_completed", duration_seconds=round(api_duration, 2))
                
                response.raise_for_status()
                data = response.json()
                result = data["choices"][0]["message"]["content"]
                
                total_duration = time.time() - start_time
                logger.info("deepseek_response_parsed", 
                           result_length=len(result), 
                           total_duration_seconds=round(total_duration, 2))
                
                return result
        except asyncio.TimeoutError:
            raise LLMTimeoutException(timeout_seconds=120)
        except httpx.TimeoutException:
            raise LLMTimeoutException(timeout_seconds=120)
        except httpx.ConnectError:
            raise LLMUnavailableException()
        except Exception as e:
            logger.error("deepseek_call_error", model=model, error=str(e))
            raise

    async def stream(self, prompt: str, model: Optional[str] = None) -> AsyncIterator[str]:
        """Stream response."""
        response = await self.generate(prompt, model)
        yield response

    async def health_check(self) -> bool:
        """Check if DeepSeek API is accessible."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": "test"}],
                        "max_tokens": 5
                    },
                    timeout=5.0
                )
                is_healthy = response.status_code == 200
                
                if is_healthy:
                    logger.info("deepseek_health_check_passed")
                else:
                    logger.warning("deepseek_health_check_failed", status=response.status_code)
                
                return is_healthy
        except Exception as e:
            logger.warning("deepseek_health_check_skipped", error=str(e))
            return True

    async def list_models(self) -> list[str]:
        """List available models."""
        return ["deepseek-chat", "deepseek-coder"]
