"""
Learnify AI 2.0 - Provider 4: OpenRouter API
"""
from app.core.config import settings
from app.services.ai.base_provider import is_valid_key
from app.services.ai.openai_compatible_provider import OpenAICompatibleProvider


class OpenRouterProvider(OpenAICompatibleProvider):
    id = "openrouter"
    name = "OpenRouter"
    priority = 4
    supports_vision = True
    is_local = False
    base_url = "https://openrouter.ai/api/v1"
    extra_headers = {
        "HTTP-Referer": "https://learnify.ai",
        "X-Title": "Learnify AI 2.0",
    }

    def _get_api_key(self) -> str:
        return (settings.OPENROUTER_API_KEY or "").strip()

    def is_configured(self) -> bool:
        return is_valid_key(settings.OPENROUTER_API_KEY)

    def default_model(self) -> str:
        return settings.OPENROUTER_MODEL or "openai/gpt-4o-mini"
