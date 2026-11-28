"""
Learnify AI 2.0 - Multi-Provider AI Architecture, Automatic Fallback, Ollama & Admin Dashboard Tests
"""
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai_state(monkeypatch):
    """Ensure clean provider credentials & invalid-key cache per test."""
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")


@pytest.fixture
def student_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "student"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def admin_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "admin"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_no_provider_configured_shows_setup_guide(student_headers, monkeypatch):
    """When no cloud keys and no Ollama models are available, return clear setup instructions and no fake AI."""
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ollama:
        mock_ollama.return_value = {
            "cli_installed": True,
            "server_running": False,
            "models": [],
            "setup_instructions": "Start Ollama (`ollama serve`) and pull a model (`ollama pull llama3.2`).",
        }
        st = client.get("/api/v1/ai/status", headers=student_headers)
        assert st.status_code == 200
        assert st.json()["any_provider_configured"] is False
        assert st.json()["active_provider"] is None

        chat = client.post("/api/v1/ai/chat", json={"message": "What is 2+2?"}, headers=student_headers)
        assert chat.status_code == 200
        assert chat.json()["is_error"] is True
        assert chat.json()["status"] == "no_provider_configured"
        assert "No AI Provider Configured" in chat.json()["content"]


def test_priority_and_automatic_fallback_openai_to_gemini(student_headers, monkeypatch):
    """If OpenAI fails (rate limit), automatically fall back to Gemini and preserve conversation context."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-openai-key-1234567890")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "AIzaSyTestGeminiKey1234567890")

    class RateLimitError(Exception):
        pass

    gemini_resp = MagicMock()
    gemini_resp.status_code = 200
    gemini_resp.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "Answer from Gemini fallback."}]}}],
        "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 8},
    }

    with patch("openai.OpenAI") as mock_openai, patch("httpx.post", return_value=gemini_resp) as mock_httpx:
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = RateLimitError("429 rate limit")
        mock_openai.return_value = mock_client

        resp = client.post(
            "/api/v1/ai/chat",
            json={"message": "Explain Newton's second law"},
            headers=student_headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is False
        assert body["content"] == "Answer from Gemini fallback."
        assert mock_httpx.called


def test_groq_and_openrouter_providers_and_multiturn_context(student_headers, monkeypatch):
    """Test Groq & OpenRouter OpenAI-compatible routing plus multi-turn follow-up context."""
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_groq_key_1234567890")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "sk-or-test-key-1234567890")

    mock_usage = SimpleNamespace(prompt_tokens=15, completion_tokens=20, total_tokens=35)
    mock_resp1 = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="First turn via Groq."))],
        usage=mock_usage,
    )
    mock_resp2 = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Follow-up via OpenRouter."))],
        usage=mock_usage,
    )

    with patch("openai.OpenAI") as mock_openai:
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [mock_resp1, mock_resp2]
        mock_openai.return_value = mock_client

        r1 = client.post(
            "/api/v1/ai/chat",
            json={"message": "What is dynamic programming?", "provider": "groq"},
            headers=student_headers,
        )
        assert r1.status_code == 200
        assert r1.json()["content"] == "First turn via Groq."
        conv_id = r1.json()["conversation_id"]

        r2 = client.post(
            "/api/v1/ai/chat",
            json={"message": "Give me a Python example of it.", "conversation_id": conv_id, "provider": "openrouter"},
            headers=student_headers,
        )
        assert r2.status_code == 200
        assert r2.json()["content"] == "Follow-up via OpenRouter."
        # Verify history passed on 2nd turn included turn 1
        second_call_msgs = mock_client.chat.completions.create.call_args_list[1].kwargs["messages"]
        assert any("dynamic programming" in str(m.get("content", "")) for m in second_call_msgs)


def test_ollama_local_provider_streaming(student_headers):
    """Test Ollama local AI detection and SSE streaming when a model is installed."""
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_detect, \
         patch("httpx.stream") as mock_stream:
        mock_detect.return_value = {
            "cli_installed": True,
            "server_running": True,
            "models": ["llama3.2:latest"],
            "setup_instructions": None,
        }

        stream_lines = [
            json.dumps({"message": {"content": "Local "}, "done": False}),
            json.dumps({"message": {"content": "Ollama!"}, "done": True, "prompt_eval_count": 5, "eval_count": 4}),
        ]
        mock_resp_ctx = MagicMock()
        mock_resp_ctx.__enter__.return_value.status_code = 200
        mock_resp_ctx.__enter__.return_value.iter_lines.return_value = iter(stream_lines)
        mock_stream.return_value = mock_resp_ctx

        resp = client.post(
            "/api/v1/ai/chat/stream",
            json={"message": "Hello Ollama", "provider": "ollama"},
            headers=student_headers,
        )
        assert resp.status_code == 200
        events = [json.loads(line[6:]) for line in resp.text.splitlines() if line.startswith("data: ")]
        tokens = "".join(e["content"] for e in events if e["type"] == "token")
        assert tokens == "Local Ollama!"


def test_admin_status_dashboard_rbac_and_no_secret_exposure(student_headers, admin_headers, monkeypatch):
    """Ensure /ai/admin/status is admin-only, never leaks API keys, and test-connection works."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-super-secret-value-99999999")

    # Student forbidden
    s_resp = client.get("/api/v1/ai/admin/status", headers=student_headers)
    assert s_resp.status_code == 403

    # Admin allowed
    a_resp = client.get("/api/v1/ai/admin/status", headers=admin_headers)
    assert a_resp.status_code == 200
    assert "sk-super-secret" not in a_resp.text
    body = a_resp.json()
    assert len(body["providers"]) == 6
    assert body["active_provider"] == "openai"

    # Test connection endpoint with mocked OpenAI
    mock_usage = SimpleNamespace(prompt_tokens=2, completion_tokens=1, total_tokens=3)
    mock_ok = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="OK"))], usage=mock_usage)
    with patch("openai.OpenAI") as mock_openai:
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_ok
        mock_openai.return_value = mock_client

        tc = client.post("/api/v1/ai/admin/test-connection/openai", headers=admin_headers)
        assert tc.status_code == 200
        assert tc.json()["connected"] is True

def test_anthropic_claude_long_memory_and_empty_message(student_headers, monkeypatch):
    """Test Anthropic Claude provider, long-chat summarization, and empty message rejection."""
    from app.services.ai_service import summarize_long_history

    # Empty / whitespace-only message rejected
    empty_resp = client.post("/api/v1/ai/chat", json={"message": "   "}, headers=student_headers)
    assert empty_resp.status_code == 422

    # Long conversation summarization preserves recent 12 turns + summary system block
    long_hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"Turn {i}"} for i in range(20)]
    compressed = summarize_long_history(long_hist, max_recent=12)
    assert len(compressed) == 13
    assert compressed[0]["role"] == "system"
    assert "Earlier Conversation Summary" in compressed[0]["content"]

    # Anthropic Claude mocked response
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "sk-ant-test-key-1234567890")
    ant_resp = MagicMock()
    ant_resp.status_code = 200
    ant_resp.json.return_value = {
        "content": [{"type": "text", "text": "Hello from Anthropic Claude."}],
        "usage": {"input_tokens": 10, "output_tokens": 6},
    }
    with patch("httpx.post", return_value=ant_resp):
        r = client.post(
            "/api/v1/ai/chat",
            json={"message": "Explain recursion simply", "provider": "anthropic", "use_memory": False},
            headers=student_headers,
        )
        assert r.status_code == 200
        assert r.json()["content"] == "Hello from Anthropic Claude."
