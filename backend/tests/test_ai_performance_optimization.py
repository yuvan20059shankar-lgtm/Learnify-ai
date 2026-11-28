"""
Learnify AI 2.0 - AI Performance Optimization, Streaming, Response Modes & Monitoring Tests
"""
import json
from types import SimpleNamespace
import uuid
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS, get_performance_summary
from app.services.ai.ollama_provider import OllamaProvider
from app.services.ai_service import summarize_long_history

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-perf-key-1234567890")


def test_summarize_long_history_preserves_recent_and_compresses_old():
    history = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"Message {i}"} for i in range(20)]
    summarized = summarize_long_history(history, max_recent=10)
    assert len(summarized) == 11
    assert summarized[0]["role"] == "system"
    assert "Earlier Conversation Summary" in summarized[0]["content"]
    assert summarized[-1]["content"] == "Message 19"


def test_ollama_keep_alive_and_cache():
    provider = OllamaProvider()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"models": [{"name": "llama3.2:latest"}]}

    with patch.object(provider._http_client, "get", return_value=mock_resp) as mock_get:
        m1 = provider._resolve_model(None)
        m2 = provider._resolve_model(None)
        assert m1 == "llama3.2:latest"
        assert m2 == "llama3.2:latest"
        # Second call hits 60s cache instead of extra /api/tags HTTP roundtrip
        assert mock_get.call_count == 1

    mock_chat = MagicMock()
    mock_chat.status_code = 200
    mock_chat.json.return_value = {
        "message": {"content": "Fast answer"},
        "prompt_eval_count": 10,
        "eval_count": 12,
        "load_duration": 5_000_000,
    }
    with patch.object(provider._http_client, "post", return_value=mock_chat) as mock_post:
        res = provider.chat("Sys", [{"role": "user", "content": "Hi"}], temperature=0.4, max_tokens=512)
        assert res["is_error"] is False
        sent_json = mock_post.call_args.kwargs["json"]
        assert sent_json["keep_alive"] == settings.OLLAMA_KEEP_ALIVE
        assert sent_json["options"]["num_predict"] == 512
        assert sent_json["options"]["num_ctx"] == settings.OLLAMA_NUM_CTX


def test_sse_streaming_fast_mode_and_admin_perf_metrics():
    email = f"perf_{uuid.uuid4().hex[:8]}@learnify.ai"
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass1", "confirm_password": "StrongPass1", "role": "admin"},
    )
    assert r_reg.status_code == 201
    hdrs = {"Authorization": f"Bearer {r_reg.json()['access_token']}"}

    chunk1 = SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Binary "))], usage=None)
    chunk2 = SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="search."))], usage=None)

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = iter([chunk1, chunk2])
        mock_cls.return_value = mc

        r_stream = client.post(
            "/api/v1/ai/chat/stream",
            headers=hdrs,
            json={"message": "Explain binary search", "response_mode": "fast"},
        )
        assert r_stream.status_code == 200
        events = [
            json.loads(line[6:])
            for line in r_stream.text.splitlines()
            if line.startswith("data: ")
        ]
        types = [e["type"] for e in events]
        assert "meta" in types
        assert "token" in types
        assert "done" in types
        done_evt = next(e for e in events if e["type"] == "done")
        assert "ttft_ms" in done_evt
        assert "tokens_per_sec" in done_evt

    r_admin = client.get("/api/v1/ai/admin/status", headers=hdrs)
    assert r_admin.status_code == 200
    perf = r_admin.json()["performance"]
    assert perf["sample_count"] >= 1
    assert get_performance_summary()["sample_count"] >= 1
