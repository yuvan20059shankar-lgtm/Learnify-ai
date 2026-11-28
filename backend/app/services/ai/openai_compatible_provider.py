"""
Learnify AI 2.0 - OpenAI-Compatible Provider Base (OpenAI, Groq, OpenRouter)
"""
from typing import Any, Dict, Generator, List, Optional, Tuple
from app.services.ai.base_provider import BaseAIProvider, format_openai_messages, map_provider_exception


class OpenAICompatibleProvider(BaseAIProvider):
    base_url: Optional[str] = None
    extra_headers: Optional[Dict[str, str]] = None

    def _get_api_key(self) -> str:
        return ""

    def _select_model(self, model: Optional[str], image_paths: Optional[List[Tuple[str, str]]]) -> str:
        return model or self.default_model()

    def _create_client(self):
        from openai import OpenAI
        kwargs: Dict[str, Any] = {
            "api_key": self._get_api_key(),
            "timeout": self.get_timeout(),
        }
        if self.base_url:
            kwargs["base_url"] = self.base_url
        if self.extra_headers:
            kwargs["default_headers"] = self.extra_headers
        return OpenAI(**kwargs)

    def chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Dict[str, Any]:
        model_to_use = self._select_model(model, image_paths)
        messages = format_openai_messages(
            system_prompt, history, image_paths=image_paths, support_vision=self.supports_vision
        )
        try:
            client = self._create_client()
            resp = client.chat.completions.create(
                model=model_to_use,
                messages=messages,
                temperature=self.get_temperature(),
                max_tokens=self.get_max_tokens(),
            )
            content = resp.choices[0].message.content or ""
            usage = getattr(resp, "usage", None)
            return {
                "status": "success",
                "provider": self.id,
                "provider_name": self.name,
                "content": content,
                "model_used": model_to_use,
                "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
                "total_tokens": getattr(usage, "total_tokens", 0) or 0,
                "is_error": False,
            }
        except Exception as exc:
            err_code, err_msg, _ = map_provider_exception(exc, self.name, model_to_use)
            return {
                "status": err_code,
                "provider": self.id,
                "provider_name": self.name,
                "content": err_msg,
                "model_used": model_to_use,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "is_error": True,
            }

    def stream_chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        model_to_use = self._select_model(model, image_paths)
        messages = format_openai_messages(
            system_prompt, history, image_paths=image_paths, support_vision=self.supports_vision
        )
        try:
            client = self._create_client()
            kwargs: Dict[str, Any] = {
                "model": model_to_use,
                "messages": messages,
                "temperature": self.get_temperature(),
                "max_tokens": self.get_max_tokens(),
                "stream": True,
            }
            if self.id == "openai":
                kwargs["stream_options"] = {"include_usage": True}

            stream = client.chat.completions.create(**kwargs)
            prompt_toks = 0
            comp_toks = 0
            for chunk in stream:
                usage = getattr(chunk, "usage", None)
                if usage:
                    prompt_toks = getattr(usage, "prompt_tokens", 0) or 0
                    comp_toks = getattr(usage, "completion_tokens", 0) or 0
                choices = getattr(chunk, "choices", None)
                if choices and len(choices) > 0:
                    delta = choices[0].delta
                    if delta and getattr(delta, "content", None):
                        yield {"type": "token", "content": delta.content}

            yield {
                "type": "done",
                "provider": self.id,
                "provider_name": self.name,
                "model_used": model_to_use,
                "prompt_tokens": prompt_toks,
                "completion_tokens": comp_toks,
                "total_tokens": prompt_toks + comp_toks,
            }
        except Exception as exc:
            err_code, err_msg, _ = map_provider_exception(exc, self.name, model_to_use)
            yield {
                "type": "error",
                "provider": self.id,
                "provider_name": self.name,
                "code": err_code,
                "message": err_msg,
            }

    def test_connection(self) -> Dict[str, Any]:
        if not self.is_configured():
            return {
                "provider": self.id,
                "connected": False,
                "status": "not_configured",
                "message": f"{self.name} API key is not configured.",
                "model": self.default_model(),
            }
        res = self.chat(
            system_prompt="Reply with the single word OK.",
            history=[{"role": "user", "content": "OK"}],
        )
        if not res["is_error"]:
            return {
                "provider": self.id,
                "connected": True,
                "status": "connected",
                "message": f"{self.name} ({res['model_used']}) responded successfully.",
                "model": res["model_used"],
            }
        return {
            "provider": self.id,
            "connected": False,
            "status": res["status"],
            "message": res["content"],
            "model": res["model_used"],
        }
