"""
Learnify AI 2.0 - Provider 5: Ollama Local AI (Free Local Models)
Detects local Ollama server, lists installed models, handles missing models cleanly.
"""
import json
import shutil
import time
from typing import Any, Dict, Generator, List, Optional, Tuple
import httpx
from app.core.config import settings
from app.services.ai.base_provider import (
    BaseAIProvider,
    encode_image_base64,
    map_provider_exception,
)


class OllamaProvider(BaseAIProvider):
    id = "ollama"
    name = "Ollama (Local)"
    priority = 5
    supports_vision = True
    is_local = True

    def __init__(self):
        self._http_client = httpx.Client(
            timeout=httpx.Timeout(connect=5.0, read=90.0, write=15.0, pool=5.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )
        self._cache_info: Optional[Dict[str, Any]] = None
        self._cache_ts: float = 0.0

    def _base_url(self) -> str:
        return (settings.OLLAMA_BASE_URL or "http://localhost:11434").rstrip("/")

    def default_model(self) -> str:
        return settings.OLLAMA_MODEL or "llama3.2"

    def detect_server_and_models(self, use_cache: bool = False) -> Dict[str, Any]:
        """Inspect whether Ollama CLI is installed, server is running, and which models exist."""
        now = time.monotonic()
        if use_cache and self._cache_info is not None and (now - self._cache_ts) < 60.0:
            return self._cache_info

        cli_installed = shutil.which("ollama") is not None
        try:
            resp = self._http_client.get(f"{self._base_url()}/api/tags", timeout=2.0)
            if resp.status_code == 200:
                models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
                info = {
                    "cli_installed": cli_installed,
                    "server_running": True,
                    "models": models,
                    "setup_instructions": None if models else f"Ollama is running, but no models are installed. Run: `ollama pull {self.default_model()}`",
                }
                self._cache_info = info
                self._cache_ts = now
                return info
        except Exception:
            pass

        info = {
            "cli_installed": cli_installed,
            "server_running": False,
            "models": [],
            "setup_instructions": (
                f"Start Ollama (`ollama serve`) and pull a model (`ollama pull {self.default_model()}`)."
                if cli_installed
                else "Install Ollama from https://ollama.com, run `ollama serve`, then `ollama pull llama3.2`."
            ),
        }
        self._cache_info = info
        self._cache_ts = now
        return info

    def is_configured(self) -> bool:
        """True only when Ollama server is running AND at least one model is installed."""
        info = self.detect_server_and_models()
        return bool(info["server_running"] and len(info["models"]) > 0)

    def _resolve_model(self, requested_model: Optional[str]) -> str:
        info = self.detect_server_and_models(use_cache=True)
        models = info["models"]
        target = requested_model or self.default_model()
        if not models:
            return target
        if target in models:
            return target
        # Match base name like llama3.2 -> llama3.2:latest
        for m in models:
            if m.split(":")[0] == target.split(":")[0]:
                return m
        return models[0] if not requested_model else target

    def _build_messages(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        image_paths: Optional[List[Tuple[str, str]]] = None,
    ) -> List[Dict[str, Any]]:
        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for i, msg in enumerate(history):
            entry: Dict[str, Any] = {"role": msg.get("role", "user"), "content": msg.get("content", "")}
            is_last_user = (i == len(history) - 1) and entry["role"] == "user"
            if is_last_user and image_paths:
                imgs = []
                for p, _ in image_paths:
                    try:
                        imgs.append(encode_image_base64(p))
                    except OSError:
                        continue
                if imgs:
                    entry["images"] = imgs
            messages.append(entry)
        return messages

    def chat(
        self,
        system_prompt: str,
        history: List[Dict[str, Any]],
        model: Optional[str] = None,
        image_paths: Optional[List[Tuple[str, str]]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        model_to_use = self._resolve_model(model)
        messages = self._build_messages(system_prompt, history, image_paths=image_paths)
        try:
            resp = self._http_client.post(
                f"{self._base_url()}/api/chat",
                json={
                    "model": model_to_use,
                    "messages": messages,
                    "stream": False,
                    "keep_alive": settings.OLLAMA_KEEP_ALIVE,
                    "options": {
                        "temperature": temperature if temperature is not None else self.get_temperature(),
                        "num_predict": max_tokens if max_tokens is not None else self.get_max_tokens(),
                        "num_ctx": settings.OLLAMA_NUM_CTX,
                    },
                },
                timeout=max(self.get_timeout(), 60),
            )
            if resp.status_code != 200:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            p_tok = data.get("prompt_eval_count", 0) or 0
            c_tok = data.get("eval_count", 0) or 0
            load_ms = round((data.get("load_duration", 0) or 0) / 1e6, 1)
            return {
                "status": "success",
                "provider": self.id,
                "provider_name": self.name,
                "content": data.get("message", {}).get("content", ""),
                "model_used": model_to_use,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": p_tok + c_tok,
                "load_ms": load_ms,
                "is_error": False,
            }
        except Exception as exc:
            self._cache_info = None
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
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        model_to_use = self._resolve_model(model)
        messages = self._build_messages(system_prompt, history, image_paths=image_paths)
        try:
            p_tok = 0
            c_tok = 0
            load_ms = 0.0
            with self._http_client.stream(
                "POST",
                f"{self._base_url()}/api/chat",
                json={
                    "model": model_to_use,
                    "messages": messages,
                    "stream": True,
                    "keep_alive": settings.OLLAMA_KEEP_ALIVE,
                    "options": {
                        "temperature": temperature if temperature is not None else self.get_temperature(),
                        "num_predict": max_tokens if max_tokens is not None else self.get_max_tokens(),
                        "num_ctx": settings.OLLAMA_NUM_CTX,
                    },
                },
                timeout=max(self.get_timeout(), 60),
            ) as resp:
                if resp.status_code != 200:
                    body = resp.read().decode("utf-8", errors="ignore")
                    raise RuntimeError(f"HTTP {resp.status_code}: {body[:200]}")
                for line in resp.iter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    token = data.get("message", {}).get("content")
                    if token:
                        yield {"type": "token", "content": token}
                    if data.get("done"):
                        p_tok = data.get("prompt_eval_count", 0) or 0
                        c_tok = data.get("eval_count", 0) or 0
                        load_ms = round((data.get("load_duration", 0) or 0) / 1e6, 1)

            yield {
                "type": "done",
                "provider": self.id,
                "provider_name": self.name,
                "model_used": model_to_use,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": p_tok + c_tok,
                "load_ms": load_ms,
            }
        except Exception as exc:
            self._cache_info = None
            err_code, err_msg, _ = map_provider_exception(exc, self.name, model_to_use)
            yield {
                "type": "error",
                "provider": self.id,
                "provider_name": self.name,
                "code": err_code,
                "message": err_msg,
            }

    def test_connection(self) -> Dict[str, Any]:
        info = self.detect_server_and_models()
        if not info["server_running"]:
            return {
                "provider": self.id,
                "connected": False,
                "status": "server_offline",
                "message": info["setup_instructions"],
                "model": self.default_model(),
                "models": [],
            }
        if not info["models"]:
            return {
                "provider": self.id,
                "connected": False,
                "status": "no_models_installed",
                "message": info["setup_instructions"],
                "model": self.default_model(),
                "models": [],
            }
        res = self.chat("Reply with OK.", [{"role": "user", "content": "OK"}])
        if not res["is_error"]:
            return {
                "provider": self.id,
                "connected": True,
                "status": "connected",
                "message": f"Ollama local model '{res['model_used']}' responded successfully.",
                "model": res["model_used"],
                "models": info["models"],
            }
        return {
            "provider": self.id,
            "connected": False,
            "status": res["status"],
            "message": res["content"],
            "model": res["model_used"],
            "models": info["models"],
        }

    def get_status(self) -> Dict[str, Any]:
        info = self.detect_server_and_models()
        return {
            "id": self.id,
            "name": self.name,
            "priority": self.priority,
            "configured": bool(info["server_running"] and len(info["models"]) > 0),
            "default_model": self._resolve_model(None),
            "supports_vision": self.supports_vision,
            "is_local": True,
            "cli_installed": info["cli_installed"],
            "server_running": info["server_running"],
            "available_models": info["models"],
            "setup_instructions": info["setup_instructions"],
        }
