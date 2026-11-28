"""
Learnify AI 2.0 - Universal AI Tutor (ChatGPT-Style) Comprehensive Tests
"""
import io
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
def reset_default_provider(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")


@pytest.fixture
def auth_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "student"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_ai_status_and_missing_api_key_no_fake_answers(auth_headers, monkeypatch):
    """When no AI provider is configured, return explicit warning and never simulate ChatGPT."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ollama:
        mock_ollama.return_value = {
            "cli_installed": False,
            "server_running": False,
            "models": [],
            "setup_instructions": "Install Ollama",
        }
        status_resp = client.get("/api/v1/ai/status", headers=auth_headers)
        assert status_resp.status_code == 200
        assert status_resp.json()["openai_configured"] is False

        chat_resp = client.post(
            "/api/v1/ai/chat",
            json={"message": "What is quantum entanglement?", "mode": "Universal Chat"},
            headers=auth_headers,
        )
        assert chat_resp.status_code == 200
        data = chat_resp.json()
        assert data["is_error"] is True
        assert data["status"] == "no_provider_configured"
        assert "No AI Provider Configured" in data["content"]


def test_mocked_openai_success_edit_regenerate_and_feedback(auth_headers, monkeypatch):
    """Test real OpenAI SDK path (mocked), editing user message, regenerating assistant reply, and feedback."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-valid-key-1234567890")

    mock_usage = SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50)
    mock_choice = SimpleNamespace(message=SimpleNamespace(content="Here is a Python binary search:\n```python\ndef bs(a, x):\n    pass\n```"))
    mock_resp = SimpleNamespace(choices=[mock_choice], usage=mock_usage)

    with patch("openai.OpenAI") as mock_openai_cls:
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_resp
        mock_openai_cls.return_value = mock_client

        # 1. Initial chat
        resp = client.post(
            "/api/v1/ai/chat",
            json={"message": "Write binary search in Python", "mode": "Practical Examples"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_error"] is False
        assert body["status"] == "success"
        assert "```python" in body["content"]
        conv_id = body["conversation_id"]
        user_msg_id = body["user_message_id"]
        assistant_msg_id = body["message_id"]

        # 2. Regenerate assistant message
        mock_choice_regen = SimpleNamespace(message=SimpleNamespace(content="Regenerated binary search explanation."))
        mock_client.chat.completions.create.return_value = SimpleNamespace(choices=[mock_choice_regen], usage=mock_usage)
        regen_resp = client.post(f"/api/v1/ai/messages/{assistant_msg_id}/regenerate", headers=auth_headers)
        assert regen_resp.status_code == 200
        assert regen_resp.json()["content"] == "Regenerated binary search explanation."

        # 3. Edit previous user message (creates new assistant response)
        edit_resp = client.post(
            "/api/v1/ai/chat",
            json={
                "message": "Write binary search in TypeScript instead",
                "conversation_id": conv_id,
                "edit_message_id": user_msg_id,
                "mode": "Universal Chat",
            },
            headers=auth_headers,
        )
        assert edit_resp.status_code == 200
        assert edit_resp.json()["is_error"] is False
        new_assistant_msg_id = edit_resp.json()["message_id"]

        # 4. Submit feedback on the new assistant message
        fb_resp = client.post(
            f"/api/v1/ai/messages/{new_assistant_msg_id}/feedback",
            json={"rating": 1, "comment": "Very clear"},
            headers=auth_headers,
        )
        assert fb_resp.status_code == 200
        assert fb_resp.json()["rating"] == 1


@pytest.mark.parametrize(
    "exc_name,expected_status",
    [
        ("AuthenticationError: invalid api key", "invalid_api_key"),
        ("RateLimitError: 429 rate limit", "rate_limited"),
        ("APIConnectionError: connection failed", "network_error"),
    ],
)
def test_openai_error_mapping(auth_headers, monkeypatch, exc_name, expected_status):
    """Ensure OpenAI API errors are surfaced cleanly without fake responses or stack traces."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-valid-key-1234567890")

    class CustomExc(Exception):
        pass

    CustomExc.__name__ = exc_name.split(":")[0]

    with patch("openai.OpenAI") as mock_openai_cls, \
         patch("app.services.ai.ollama_provider.OllamaProvider.is_configured", return_value=False):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = CustomExc(exc_name)
        mock_openai_cls.return_value = mock_client

        resp = client.post(
            "/api/v1/ai/chat",
            json={"message": "Hello"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_error"] is True
        assert data["status"] == expected_status


def test_sse_streaming_endpoint(auth_headers, monkeypatch):
    """Test SSE /api/v1/ai/chat/stream emits meta, token, and done events."""
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-valid-key-1234567890")

    chunk1 = SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Hello "))], usage=None)
    chunk2 = SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="World!"))], usage=None)
    chunk3 = SimpleNamespace(choices=[], usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15))

    with patch("openai.OpenAI") as mock_openai_cls:
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = iter([chunk1, chunk2, chunk3])
        mock_openai_cls.return_value = mock_client

        resp = client.post(
            "/api/v1/ai/chat/stream",
            json={"message": "Say hello", "mode": "Universal Chat"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        events = []
        for line in resp.text.splitlines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))

        types = [e["type"] for e in events]
        assert "meta" in types
        assert "token" in types
        assert "done" in types
        tokens = "".join(e["content"] for e in events if e["type"] == "token")
        assert tokens == "Hello World!"


def test_conversation_lifecycle_search_save_rename_delete(auth_headers):
    """Test creating, listing, searching, saving, renaming, and deleting conversations."""
    c_resp = client.post(
        "/api/v1/ai/conversations",
        json={"title": "Quantum Mechanics Notes", "mode": "Universal Chat"},
        headers=auth_headers,
    )
    assert c_resp.status_code in (200, 201)
    conv_id = c_resp.json()["id"]

    # Search
    list_resp = client.get("/api/v1/ai/conversations", params={"search": "Quantum"}, headers=auth_headers)
    assert list_resp.status_code == 200
    assert any(c["id"] == conv_id for c in list_resp.json())

    # Rename & Save
    patch_resp = client.patch(
        f"/api/v1/ai/conversations/{conv_id}",
        json={"title": "Saved Quantum Thread", "is_saved": True},
        headers=auth_headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == "Saved Quantum Thread"
    assert patch_resp.json()["is_saved"] is True

    # Filter saved_only
    saved_resp = client.get("/api/v1/ai/conversations", params={"saved_only": True}, headers=auth_headers)
    assert any(c["id"] == conv_id for c in saved_resp.json())

    # Delete
    del_resp = client.delete(f"/api/v1/ai/conversations/{conv_id}", headers=auth_headers)
    assert del_resp.status_code in (200, 204)


def test_attachments_upload_web_search_and_preferences(auth_headers, monkeypatch):
    """Test image/text attachment upload, web search unavailable notice, and user preferences."""
    # 1. Text file attachment
    txt_file = ("notes.txt", io.BytesIO(b"Binary search requires a sorted array."), "text/plain")
    up_txt = client.post("/api/v1/ai/attachments/upload", files={"file": txt_file}, headers=auth_headers)
    assert up_txt.status_code in (200, 201)
    assert up_txt.json()["is_image"] is False
    assert up_txt.json()["has_extracted_text"] is True

    # 2. Image attachment
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    img_file = ("diagram.png", io.BytesIO(png_bytes), "image/png")
    up_img = client.post("/api/v1/ai/attachments/upload", files={"file": img_file}, headers=auth_headers)
    assert up_img.status_code in (200, 201)
    assert up_img.json()["is_image"] is True

    # 3. Web search without Tavily key
    monkeypatch.setattr(settings, "TAVILY_API_KEY", "")
    ws_resp = client.post("/api/v1/ai/search", json={"query": "Latest Python release"}, headers=auth_headers)
    assert ws_resp.status_code == 200
    assert ws_resp.json()["available"] is False

    # 4. User preferences GET & PUT
    put_pref = client.put(
        "/api/v1/ai/preferences",
        json={
            "preferred_length": "Detailed",
            "explanation_difficulty": "Advanced",
            "preferred_language": "English",
            "learning_style": "Step-by-Step",
            "response_tone": "Technical",
        },
        headers=auth_headers,
    )
    assert put_pref.status_code == 200
    assert put_pref.json()["preferred_length"] == "Detailed"
    get_pref = client.get("/api/v1/ai/preferences", headers=auth_headers)
    assert get_pref.status_code == 200
    assert get_pref.json()["explanation_difficulty"] == "Advanced"
