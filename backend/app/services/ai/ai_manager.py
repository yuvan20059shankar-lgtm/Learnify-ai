"""
Learnify AI 2.0 - Centralized AI Manager
Handles automatic provider selection, fallback, error tracking, and cost estimation.
"""
from collections import deque
from datetime import datetime, timezone
import time
from typing import Any, Deque, Dict, Generator, List, Optional, Tuple
from app.services.ai.provider_registry import provider_registry

# Keep last 25 provider errors in memory for Admin AI Service Status Dashboard (never stores secrets)
_RECENT_ERRORS: Deque[Dict[str, Any]] = deque(maxlen=25)
# Track recent latency & throughput metrics for Admin AI Performance Monitoring
_PERF_METRICS: Deque[Dict[str, Any]] = deque(maxlen=50)
# Track providers whose credentials failed with invalid_api_key so we don't repeatedly hammer them
_INVALID_CREDENTIAL_PROVIDERS: set = set()

RESPONSE_MODE_PARAMS: Dict[str, Dict[str, Any]] = {
    "fast": {"temperature": 0.4, "max_tokens": 512},
    "balanced": {"temperature": 0.65, "max_tokens": 1200},
    "detailed": {"temperature": 0.75, "max_tokens": 2560},
}


def record_performance_metric(
    provider_id: str,
    model: str,
    response_mode: str,
    ttft_ms: float,
    total_ms: float,
    tokens_generated: int,
    load_ms: float = 0.0,
    status: str = "success",
) -> None:
    gen_seconds = max((total_ms - ttft_ms) / 1000.0, 0.001)
    tps = round(tokens_generated / gen_seconds, 2) if tokens_generated > 0 else 0.0
    _PERF_METRICS.appendleft({
        "provider": provider_id,
        "model": model,
        "response_mode": response_mode,
        "ttft_ms": round(ttft_ms, 1),
        "total_ms": round(total_ms, 1),
        "load_ms": round(load_ms, 1),
        "tokens_generated": tokens_generated,
        "tokens_per_sec": tps,
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


def get_performance_summary() -> Dict[str, Any]:
    items = list(_PERF_METRICS)
    ok_items = [m for m in items if m["status"] == "success"]
    failed_count = sum(1 for m in items if m["status"] != "success")
    avg_ttft = round(sum(m["ttft_ms"] for m in ok_items) / len(ok_items), 1) if ok_items else 0.0
    avg_total = round(sum(m["total_ms"] for m in ok_items) / len(ok_items), 1) if ok_items else 0.0
    avg_tps = round(sum(m["tokens_per_sec"] for m in ok_items) / len(ok_items), 2) if ok_items else 0.0
    return {
        "sample_count": len(items),
        "failed_requests": failed_count,
        "avg_ttft_ms": avg_ttft,
        "avg_total_ms": avg_total,
        "avg_tokens_per_sec": avg_tps,
        "recent": items[:15],
    }

# Approximate USD cost per 1M tokens (input, output)
_COST_PER_1M: Dict[str, Tuple[float, float]] = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "llama-3.3-70b-versatile": (0.0, 0.0),
    "openai/gpt-4o-mini": (0.15, 0.60),
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = _COST_PER_1M.get((model or "").lower(), (0.0, 0.0))
    return round((prompt_tokens * rates[0] + completion_tokens * rates[1]) / 1_000_000.0, 6)


def record_provider_error(provider_id: str, code: str, message: str) -> None:
    _RECENT_ERRORS.appendleft({
        "provider": provider_id,
        "code": code,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    if code == "invalid_api_key":
        _INVALID_CREDENTIAL_PROVIDERS.add(provider_id)


def clear_invalid_provider(provider_id: str) -> None:
    _INVALID_CREDENTIAL_PROVIDERS.discard(provider_id)


def get_recent_errors() -> List[Dict[str, Any]]:
    return list(_RECENT_ERRORS)


def no_provider_configured_message() -> str:
    ollama = provider_registry.get("ollama")
    ollama_status = ollama.get_status() if ollama else {}
    ollama_note = ollama_status.get("setup_instructions") or "Install Ollama and run `ollama pull llama3.2`."
    return (
        "⚠️ **No AI Provider Configured**\n\n"
        "Learnify AI requires at least one configured AI provider (cloud API key or local Ollama model) to generate real responses.\n\n"
        "**Option A — Free Local AI (Ollama):**\n"
        f"- {ollama_note}\n\n"
        "**Option B — Cloud AI Provider (`backend/.env`):**\n"
        "- Copy `backend/.env.example` to `backend/.env` and set one of: `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY`, then restart the backend server."
    )


def execute_chat_with_fallback(
    system_prompt: str,
    history: List[Dict[str, Any]],
    preferred_provider: Optional[str] = None,
    preferred_model: Optional[str] = None,
    image_paths: Optional[List[Tuple[str, str]]] = None,
    response_mode: str = "balanced",
) -> Dict[str, Any]:
    candidates = provider_registry.get_ordered_configured(preferred_provider)
    # Skip providers known to have invalid credentials unless explicitly requested by user
    if not preferred_provider:
        filtered = [p for p in candidates if p.id not in _INVALID_CREDENTIAL_PROVIDERS]
        if filtered:
            candidates = filtered

    if not candidates:
        return {
            "status": "no_provider_configured",
            "provider": None,
            "provider_name": None,
            "content": no_provider_configured_message(),
            "model_used": "none",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "is_error": True,
        }

    mode_cfg = RESPONSE_MODE_PARAMS.get((response_mode or "balanced").lower(), RESPONSE_MODE_PARAMS["balanced"])
    last_error: Optional[Dict[str, Any]] = None
    for idx, provider in enumerate(candidates):
        model_arg = preferred_model if (idx == 0 and preferred_provider == provider.id) else None
        t0 = time.perf_counter()
        if provider.id == "ollama":
            res = provider.chat(
                system_prompt=system_prompt,
                history=history,
                model=model_arg,
                image_paths=image_paths,
                temperature=mode_cfg["temperature"],
                max_tokens=mode_cfg["max_tokens"],
            )
        else:
            res = provider.chat(
                system_prompt=system_prompt,
                history=history,
                model=model_arg,
                image_paths=image_paths,
            )
        total_ms = (time.perf_counter() - t0) * 1000.0
        if not res["is_error"]:
            clear_invalid_provider(provider.id)
            record_performance_metric(
                provider_id=provider.id,
                model=res.get("model_used", ""),
                response_mode=response_mode,
                ttft_ms=total_ms,
                total_ms=total_ms,
                tokens_generated=res.get("completion_tokens", 0),
                load_ms=res.get("load_ms", 0.0),
                status="success",
            )
            if idx > 0 and last_error:
                res["fallback_from"] = last_error.get("provider")
            return res

        record_provider_error(provider.id, res["status"], res["content"])
        record_performance_metric(
            provider_id=provider.id,
            model=res.get("model_used", ""),
            response_mode=response_mode,
            ttft_ms=total_ms,
            total_ms=total_ms,
            tokens_generated=0,
            status=res.get("status", "error"),
        )
        last_error = res

    return {
        "status": last_error["status"] if last_error else "all_providers_failed",
        "provider": last_error.get("provider") if last_error else None,
        "provider_name": last_error.get("provider_name") if last_error else None,
        "content": f"⚠️ **All configured AI providers failed.** Last error: {last_error['content']}" if last_error else "⚠️ **All configured AI providers failed.**",
        "model_used": last_error.get("model_used", "none") if last_error else "none",
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "is_error": True,
    }


def stream_chat_with_fallback(
    system_prompt: str,
    history: List[Dict[str, Any]],
    preferred_provider: Optional[str] = None,
    preferred_model: Optional[str] = None,
    image_paths: Optional[List[Tuple[str, str]]] = None,
    response_mode: str = "balanced",
) -> Generator[Dict[str, Any], None, None]:
    candidates = provider_registry.get_ordered_configured(preferred_provider)
    if not preferred_provider:
        filtered = [p for p in candidates if p.id not in _INVALID_CREDENTIAL_PROVIDERS]
        if filtered:
            candidates = filtered

    if not candidates:
        yield {
            "type": "error",
            "code": "no_provider_configured",
            "message": no_provider_configured_message(),
        }
        return

    mode_cfg = RESPONSE_MODE_PARAMS.get((response_mode or "balanced").lower(), RESPONSE_MODE_PARAMS["balanced"])
    last_error_evt: Optional[Dict[str, Any]] = None
    for idx, provider in enumerate(candidates):
        model_arg = preferred_model if (idx == 0 and preferred_provider == provider.id) else None
        emitted_tokens = False
        had_error = False
        t0 = time.perf_counter()
        ttft_ms: Optional[float] = None
        token_chunks = 0

        stream_iter = (
            provider.stream_chat(
                system_prompt=system_prompt,
                history=history,
                model=model_arg,
                image_paths=image_paths,
                temperature=mode_cfg["temperature"],
                max_tokens=mode_cfg["max_tokens"],
            )
            if provider.id == "ollama"
            else provider.stream_chat(
                system_prompt=system_prompt,
                history=history,
                model=model_arg,
                image_paths=image_paths,
            )
        )

        for evt in stream_iter:
            if evt["type"] == "token":
                if ttft_ms is None:
                    ttft_ms = (time.perf_counter() - t0) * 1000.0
                emitted_tokens = True
                token_chunks += 1
                yield evt
            elif evt["type"] == "done":
                total_ms = (time.perf_counter() - t0) * 1000.0
                final_ttft = ttft_ms if ttft_ms is not None else total_ms
                c_tok = evt.get("completion_tokens", 0) or token_chunks
                load_ms = evt.get("load_ms", 0.0) or 0.0
                gen_s = max((total_ms - final_ttft) / 1000.0, 0.001)
                tps = round(c_tok / gen_s, 2) if c_tok > 0 else 0.0

                clear_invalid_provider(provider.id)
                record_performance_metric(
                    provider_id=provider.id,
                    model=evt.get("model_used", ""),
                    response_mode=response_mode,
                    ttft_ms=final_ttft,
                    total_ms=total_ms,
                    tokens_generated=c_tok,
                    load_ms=load_ms,
                    status="success",
                )
                evt["ttft_ms"] = round(final_ttft, 1)
                evt["total_ms"] = round(total_ms, 1)
                evt["tokens_per_sec"] = tps
                evt["load_ms"] = round(load_ms, 1)
                if idx > 0 and last_error_evt:
                    evt["fallback_from"] = last_error_evt.get("provider")
                yield evt
                return
            elif evt["type"] == "error":
                had_error = True
                total_ms = (time.perf_counter() - t0) * 1000.0
                record_provider_error(provider.id, evt.get("code", "api_error"), evt.get("message", "Provider error"))
                record_performance_metric(
                    provider_id=provider.id,
                    model=model_arg or provider.default_model(),
                    response_mode=response_mode,
                    ttft_ms=ttft_ms or total_ms,
                    total_ms=total_ms,
                    tokens_generated=token_chunks,
                    status=evt.get("code", "api_error"),
                )
                last_error_evt = evt
                if emitted_tokens:
                    yield evt
                    return
                break

        if not had_error:
            return

    yield {
        "type": "error",
        "code": last_error_evt.get("code", "all_providers_failed") if last_error_evt else "all_providers_failed",
        "message": (
            f"All configured AI providers failed. Last error: {last_error_evt.get('message')}"
            if last_error_evt
            else "All configured AI providers failed."
        ),
    }
