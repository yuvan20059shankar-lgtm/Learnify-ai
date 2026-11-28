"""
Learnify AI 2.0 - Base AI Provider Abstraction & Shared Utilities
"""
import base64
from abc import ABC, abstractmethod
from typing import Any, Dict, Generator, List, Optional, Tuple
from app.core.config import settings


def is_valid_key(value: Optional[str]) -> bool:
    key = (value or "").strip()
    if len(key) < 12:
        return False
    lowered = key.lower()
    return not any(lowered.startswith(p) for p in ("your-", "sk-your", "replace-", "changeme"))


def encode_image_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def format_openai_messages(
    system_prompt: str,
    history: List[Dict[str, Any]],
    image_paths: Optional[List[Tuple[str, str]]] = None,
    support_vision: bool = True,
) -> List[Dict[str, Any]]:
    messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for i, msg in enumerate(history):
        role = msg.get("role", "user")
        content = msg.get("content", "")
        is_last_user = (i == len(history) - 1) and role == "user"
        if is_last_user and image_paths and support_vision:
            parts: List[Dict[str, Any]] = [{"type": "text", "text": content}]
            for img_path, mime in image_paths:
                try:
                    b64 = encode_image_base64(img_path)
                    parts.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"}
                    })
                except OSError:
                    continue
            messages.append({"role": role, "content": parts})
        else:
            messages.append({"role": role, "content": content})
    return messages


def map_provider_exception(exc: Exception, provider_name: str, model_name: str) -> Tuple[str, str, bool]:
    """
    Map provider SDK/HTTP exceptions to (error_code, user_message, should_fallback).
    Never exposes raw API keys or stack traces.
    """
    msg = str(exc).lower()
    name = type(exc).__name__
    if "AuthenticationError" in name or "401" in msg or "invalid_api_key" in msg or "api_key_invalid" in msg:
        return "invalid_api_key", f"{provider_name} API key is invalid or expired.", True
    if "RateLimitError" in name or "insufficient_quota" in msg or "429" in msg or "resource_exhausted" in msg:
        if "quota" in msg or "billing" in msg:
            return "insufficient_credits", f"{provider_name} quota/credits exhausted.", True
        return "rate_limited", f"{provider_name} rate limit reached.", True
    if "Timeout" in name or "timed out" in msg:
        return "timeout", f"{provider_name} request timed out.", True
    if "APIConnectionError" in name or "ConnectError" in name or "connection" in msg:
        return "network_error", f"Network connection to {provider_name} failed.", True
    if "NotFoundError" in name or "404" in msg or ("model" in msg and ("does not exist" in msg or "not found" in msg)):
        return "model_unavailable", f"Configured {provider_name} model '{model_name}' is unavailable.", True
    return "api_error", f"{provider_name} encountered an error while generating a response.", True


class BaseAIProvider(ABC):
    id: str = ""
    name: str = ""
    priority: int = 99
    supports_vision: bool = False
    is_local: bool = False

    def get_timeout(self) -> int:
        return settings.AI_TIMEOUT or settings.OPENAI_TIMEOUT_SECONDS or 30

    def get_temperature(self) -> float:
        return settings.AI_TEMPERATURE if settings.AI_TEMPERATURE is not None else settings.OPENAI_TEMPERATURE

    def get_max_tokens(self) -> int:
        return settings.AI_MAX_TOKENS or settings.OPENAI_MAX_TOKENS or 2048

    @abstractmethod
    def is_configured(self) -> bool:
        ...

    @abstractmethod
    def default_model(self) -> str:
        ...

    @abstractmethod
    def chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Dict[str, Any]:
        ...

    @abstractmethod
    def stream_chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        ...

    @abstractmethod
    def test_connection(self) -> Dict[str, Any]:
        ...

    def get_status(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "priority": self.priority,
            "configured": self.is_configured(),
            "default_model": self.default_model(),
            "supports_vision": self.supports_vision,
            "is_local": self.is_local,
        }
