"""
Learnify AI 2.0 - Provider 2: Google Gemini API (Official v1beta REST + SSE Streaming)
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


class GeminiProvider(BaseAIProvider):
    id = "gemini"
    name = "Google Gemini"
    priority = 2
    supports_vision = True
    is_local = False

    def is_configured(self) -> bool:
        return is_valid_key(settings.GEMINI_API_KEY)

    def default_model(self) -> str:
        return settings.GEMINI_MODEL or "gemini-2.0-flash"

    def _build_payload(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Dict[str, Any]:
        contents: List[Dict[str, Any]] = []
        for i, msg in enumerate(history):
            role = "model" if msg.get("role") == "assistant" else "user"
            parts: List[Dict[str, Any]] = [{"text": msg.get("content", "")}]
            is_last_user = (i == len(history) - 1) and role == "user"
            if is_last_user and image_paths:
                for img_path, mime in image_paths:
                    try:
                        parts.append({
                            "inline_data": {
                                "mime_type": mime,
                                "data": encode_image_base64(img_path),
                            }
                        })
                    except OSError:
                        continue
            contents.append({"role": role, "parts": parts})

        return {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "temperature": self.get_temperature(),
                "maxOutputTokens": self.get_max_tokens(),
            },
        }

    def chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> Dict[str, Any]:
        model_to_use = model or self.default_model()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_to_use}:generateContent"
        payload = self._build_payload(system_prompt, history, image_paths=image_paths)
        try:
            resp = httpx.post(
                url,
                params={"key": settings.GEMINI_API_KEY.strip()},
                json=payload,
                timeout=self.get_timeout(),
            )
            if resp.status_code != 200:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            candidates = data.get("candidates", [])
            text_parts = []
            if candidates:
                for p in candidates[0].get("content", {}).get("parts", []):
                    if "text" in p:
                        text_parts.append(p["text"])
            usage = data.get("usageMetadata", {})
            p_tok = usage.get("promptTokenCount", 0) or 0
            c_tok = usage.get("candidatesTokenCount", 0) or 0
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
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_to_use}:streamGenerateContent"
        payload = self._build_payload(system_prompt, history, image_paths=image_paths)
        try:
            p_tok = 0
            c_tok = 0
            with httpx.stream(
                "POST",
                url,
                params={"key": settings.GEMINI_API_KEY.strip(), "alt": "sse"},
                json=payload,
                timeout=self.get_timeout(),
            ) as resp:
                if resp.status_code != 200:
                    body = resp.read().decode("utf-8", errors="ignore")
                    raise RuntimeError(f"HTTP {resp.status_code}: {body[:200]}")
                for line in resp.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    chunk_str = line[6:].strip()
                    if not chunk_str:
                        continue
                    data = json.loads(chunk_str)
                    usage = data.get("usageMetadata", {})
                    if usage:
                        p_tok = usage.get("promptTokenCount", p_tok) or p_tok
                        c_tok = usage.get("candidatesTokenCount", c_tok) or c_tok
                    for cand in data.get("candidates", []):
                        for p in cand.get("content", {}).get("parts", []):
                            if p.get("text"):
                                yield {"type": "token", "content": p["text"]}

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
                "message": "GEMINI_API_KEY is not configured.",
                "model": self.default_model(),
            }
        res = self.chat("Reply with OK.", [{"role": "user", "content": "OK"}])
        if not res["is_error"]:
            return {
                "provider": self.id,
                "connected": True,
                "status": "connected",
                "message": f"Google Gemini ({res['model_used']}) responded successfully.",
                "model": res["model_used"],
            }
        return {
            "provider": self.id,
            "connected": False,
            "status": res["status"],
            "message": res["content"],
            "model": res["model_used"],
        }
