"""
Learnify AI 2.0 - Provider 3: Groq API
"""
from app.core.config import settings
from app.services.ai.base_provider import is_valid_key
from app.services.ai.openai_compatible_provider import OpenAICompatibleProvider


class GroqProvider(OpenAICompatibleProvider):
    id = "groq"
    name = "Groq"
    priority = 3
    supports_vision = False
    is_local = False
    base_url = "https://api.groq.com/openai/v1"

    def _get_api_key(self) -> str:
        return (settings.GROQ_API_KEY or "").strip()

    def is_configured(self) -> bool:
        return is_valid_key(settings.GROQ_API_KEY)

    def default_model(self) -> str:
        return settings.GROQ_MODEL or "llama-3.3-70b-versatile"
