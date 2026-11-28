"""
Learnify AI 2.0 - Anthropic Claude API Provider (Messages API + SSE Streaming + Vision)
"""
import json
from typing import Any, Dict, Generator, List, Optional, Tuple
import httpx
from app.core.config import settings
from app.services.ai.base_provider import (
    BaseAIProvider,
    encode_image_base64,
    is_valid_key,
    map_provider_exception,
)


class AnthropicProvider(BaseAIProvider):
    id = "anthropic"
    name = "Anthropic Claude"
    priority = 3
    supports_vision = True
    is_local = False

    def is_configured(self) -> bool:
        return is_valid_key(settings.ANTHROPIC_API_KEY)

    def default_model(self) -> str:
        return settings.ANTHROPIC_MODEL or "claude-3-5-sonnet-latest"

    def _headers(self) -> Dict[str, str]:
        return {
            "x-api-key": settings.ANTHROPIC_API_KEY.strip(),
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _build_messages(
        self,
        history: List[Dict[str, Any]],
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> List[Dict[str, Any]]:
        messages: List[Dict[str, Any]] = []
        for i, msg in enumerate(history):
            role = "assistant" if msg.get("role") == "assistant" else "user"
            content_text = msg.get("content", "")
            is_last_user = (i == len(history) - 1) and role == "user"
            if is_last_user and image_paths:
                blocks: List[Dict[str, Any]] = [{"type": "text", "text": content_text}]
                for img_path, mime in image_paths:
                    try:
                        blocks.append({
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": mime,
                                "data": encode_image_base64(img_path),
                            },
                        })
                    except OSError:
                        continue
                messages.append({"role": role, "content": blocks})
            else:
                messages.append({"role": role, "content": content_text})
        return messages

    def chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Dict[str, Any]:
        model_to_use = model or self.default_model()
        payload = {
            "model": model_to_use,
            "system": system_prompt,
            "max_tokens": self.get_max_tokens(),
            "temperature": self.get_temperature(),
            "messages": self._build_messages(history, image_paths=image_paths),
        }
        try:
            resp = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers=self._headers(),
                json=payload,
                timeout=self.get_timeout(),
            )
            if resp.status_code != 200:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            text_parts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
            usage = data.get("usage", {})
            p_tok = usage.get("input_tokens", 0) or 0
            c_tok = usage.get("output_tokens", 0) or 0
            return {
                "status": "success",
                "provider": self.id,
                "provider_name": self.name,
                "content": "".join(text_parts),
                "model_used": model_to_use,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": p_tok + c_tok,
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
        model_to_use = model or self.default_model()
        payload = {
            "model": model_to_use,
            "system": system_prompt,
            "max_tokens": self.get_max_tokens(),
            "temperature": self.get_temperature(),
            "stream": True,
            "messages": self._build_messages(history, image_paths=image_paths),
        }
        try:
            p_tok = 0
            c_tok = 0
            with httpx.stream(
                "POST",
                "https://api.anthropic.com/v1/messages",
                headers=self._headers(),
                json=payload,
                timeout=self.get_timeout(),
            ) as resp:
                if resp.status_code != 200:
                    body = resp.read().decode("utf-8", errors="ignore")
                    raise RuntimeError(f"HTTP {resp.status_code}: {body[:200]}")
                for line in resp.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    raw = line[6:].strip()
                    if not raw:
                        continue
                    evt = json.loads(raw)
                    etype = evt.get("type")
                    if etype == "content_block_delta":
                        delta = evt.get("delta", {})
                        if delta.get("type") == "text_delta" and delta.get("text"):
                            yield {"type": "token", "content": delta["text"]}
                    elif etype == "message_start":
                        u = evt.get("message", {}).get("usage", {})
                        p_tok = u.get("input_tokens", p_tok) or p_tok
                    elif etype == "message_delta":
                        u = evt.get("usage", {})
                        c_tok = u.get("output_tokens", c_tok) or c_tok

            yield {
                "type": "done",
                "provider": self.id,
                "provider_name": self.name,
                "model_used": model_to_use,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": p_tok + c_tok,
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
                "message": "ANTHROPIC_API_KEY is not configured.",
                "model": self.default_model(),
            }
        res = self.chat("Reply with OK.", [{"role": "user", "content": "OK"}])
        if not res["is_error"]:
            return {
                "provider": self.id,
                "connected": True,
                "status": "connected",
                "message": f"Anthropic Claude ({res['model_used']}) responded successfully.",
                "model": res["model_used"],
            }
        return {
            "provider": self.id,
            "connected": False,
            "status": res["status"],
            "message": res["content"],
            "model": res["model_used"],
        }
