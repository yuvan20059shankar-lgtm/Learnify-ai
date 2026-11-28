"""
Learnify AI 2.0 - Provider 1: OpenAI API
"""
from typing import List, Optional, Tuple
from app.core.config import settings
from app.services.ai.base_provider import is_valid_key
from app.services.ai.openai_compatible_provider import OpenAICompatibleProvider


class OpenAIProvider(OpenAICompatibleProvider):
    id = "openai"
    name = "OpenAI"
    priority = 1
    supports_vision = True
    is_local = False

    def _get_api_key(self) -> str:
        return (settings.OPENAI_API_KEY or "").strip()

    def is_configured(self) -> bool:
        return is_valid_key(settings.OPENAI_API_KEY)

    def default_model(self) -> str:
        return settings.OPENAI_MODEL or "gpt-4o-mini"

    def _select_model(self, model: Optional[str], image_paths: Optional[List[Tuple[str, str]]]) -> str:
        if model:
            return model
        if image_paths:
            return settings.OPENAI_VISION_MODEL or self.default_model()
        return self.default_model()
