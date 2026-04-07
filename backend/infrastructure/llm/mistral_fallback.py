"""
Mistral fallback provider - reuses OllamaProvider pointed at mistral:7b.
Kept as a separate class so it can be swapped for a remote Mistral API later
without touching the rest of the codebase.
"""
from infrastructure.llm.ollama_provider import OllamaProvider
from config.settings import settings


class MistralFallbackProvider(OllamaProvider):
    def __init__(self):
        super().__init__(
            base_url=settings.OLLAMA_BASE_URL,
            default_model="mistral:7b",
            fallback_model="llama3.2:3b",
        )
