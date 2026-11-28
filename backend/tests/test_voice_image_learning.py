"""
Learnify AI - Voice & Image Learning Tests
Covers Whisper voice transcription, speech synthesis metadata, image upload & deletion,
multimodal vision chat, follow-up conversation persistence, and AI provider failure handling.
"""
import io
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-voice-img-key-1234567890")


@pytest.fixture
def hdrs():
    email = f"voiceimg_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Zoe", "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _mock_chat(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
    )


def test_voice_transcribe_and_synthesize(hdrs, monkeypatch):
    # 1. Whisper transcription success (in-memory, no disk storage)
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.audio.transcriptions.create.return_value = SimpleNamespace(text="Explain photosynthesis.")
        mock_cls.return_value = mc

        tr = client.post(
            "/api/v1/ai/voice/transcribe",
            files={"audio": ("question.webm", io.BytesIO(b"RIFF....WAVEfmt "), "audio/webm")},
            headers=hdrs,
        )
        assert tr.status_code == 200
        assert tr.json()["transcribed_text"] == "Explain photosynthesis."

    # 2. Empty audio -> 400
    empty = client.post(
        "/api/v1/ai/voice/transcribe",
        files={"audio": ("empty.webm", io.BytesIO(b""), "audio/webm")},
        headers=hdrs,
    )
    assert empty.status_code == 400

    # 3. Synthesize endpoint
    syn = client.post("/api/v1/ai/voice/synthesize", json={"text": "Chlorophyll absorbs sunlight."}, headers=hdrs)
    assert syn.status_code == 200
    assert syn.json()["audio_format"] == "browser_speech_synthesis"

    # 4. Missing OpenAI key -> 503
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    fail = client.post(
        "/api/v1/ai/voice/transcribe",
        files={"audio": ("q.webm", io.BytesIO(b"1234"), "audio/webm")},
        headers=hdrs,
    )
    assert fail.status_code == 503


def test_multimodal_image_upload_chat_followup_and_delete(hdrs):
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    up = client.post(
        "/api/v1/ai/attachments/upload",
        files={"file": ("diagram.png", io.BytesIO(png_bytes), "image/png")},
        headers=hdrs,
    )
    assert up.status_code == 201
    att_id = up.json()["id"]
    assert up.json()["is_image"] is True

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_chat("This diagram shows a plant cell with chloroplasts.")
        mock_cls.return_value = mc

        # Initial multimodal chat
        c1 = client.post(
            "/api/v1/ai/chat",
            json={"message": "Explain this diagram for a High School student.", "attachment_ids": [att_id]},
            headers=hdrs,
        )
        assert c1.status_code == 200
        conv_id = c1.json()["conversation_id"]
        assert "chloroplasts" in c1.json()["content"].lower()

        # Follow-up in same conversation
        c2 = client.post(
            "/api/v1/ai/chat",
            json={"message": "Generate 2 practice questions from it.", "conversation_id": conv_id},
            headers=hdrs,
        )
        assert c2.status_code == 200
        assert c2.json()["conversation_id"] == conv_id

    # Conversation history persisted
    conv = client.get(f"/api/v1/ai/conversations/{conv_id}", headers=hdrs)
    assert conv.status_code == 200
    assert len(conv.json()["messages"]) == 4

    # Delete attachment
    d_att = client.delete(f"/api/v1/ai/attachments/{att_id}", headers=hdrs)
    assert d_att.status_code in (200, 204)
