"""
Learnify AI - Voice & Image Interaction Tutor Tests
Covers image upload validation (PNG/JPEG/corrupted/empty), attachment deletion with
ownership checks, visual Q&A prompts (math/diagram), multimodal follow-up turns,
system prompt visual honesty rules, and AI provider failure handling.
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
from app.services.ai_service import build_universal_system_prompt

client = TestClient(app)

VALID_PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
VALID_JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-vision-key-1234567890")


def _register_headers(prefix: str = "vis") -> dict:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Aria", "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def hdrs():
    return _register_headers("vis")


def _mock_ai(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=25, completion_tokens=40, total_tokens=65),
    )


def test_visual_system_prompt_honesty_rule():
    prompt = build_universal_system_prompt(style="Universal Chat")
    assert "NEVER invent labels, numbers, or details not visible in the image" in prompt


def test_image_upload_validation_and_deletion(hdrs):
    # Valid PNG
    r_png = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("diagram.png", io.BytesIO(VALID_PNG), "image/png")},
    )
    assert r_png.status_code == 201
    png_id = r_png.json()["id"]
    assert r_png.json()["is_image"] is True
    assert r_png.json()["file_type"] == "png"

    # Valid JPEG
    r_jpg = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("notes.jpg", io.BytesIO(VALID_JPEG), "image/jpeg")},
    )
    assert r_jpg.status_code == 201
    assert r_jpg.json()["is_image"] is True

    # Corrupted PNG (text disguised as .png)
    r_bad = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("fake.png", io.BytesIO(b"not really a png"), "image/png")},
    )
    assert r_bad.status_code == 400
    assert "Invalid or corrupted image" in r_bad.json()["detail"]

    # Empty image
    r_empty = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("empty.png", io.BytesIO(b""), "image/png")},
    )
    assert r_empty.status_code == 400

    # Unsupported extension
    r_exe = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("bad.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert r_exe.status_code == 400

    # Ownership check on delete
    other_hdrs = _register_headers("other")
    r_forbidden = client.delete(f"/api/v1/ai/attachments/{png_id}", headers=other_hdrs)
    assert r_forbidden.status_code == 404

    # Owner delete succeeds and second delete returns 404
    r_del = client.delete(f"/api/v1/ai/attachments/{png_id}", headers=hdrs)
    assert r_del.status_code == 200
    assert r_del.json()["status"] == "deleted"

    r_del2 = client.delete(f"/api/v1/ai/attachments/{png_id}", headers=hdrs)
    assert r_del2.status_code == 404


def test_visual_qa_and_multimodal_followup(hdrs):
    r_img = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("equation.png", io.BytesIO(VALID_PNG), "image/png")},
    )
    assert r_img.status_code == 201
    att_id = r_img.json()["id"]

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.side_effect = [
            _mock_ai("Step 1: From the image, solve $2x + 4 = 10$, giving $x = 3$."),
            _mock_ai("Following up on $2x + 4 = 10$, substituting $x = 3$ gives $2(3) + 4 = 10$."),
        ]
        mock_cls.return_value = mc

        # Turn 1: Visual Q&A
        r1 = client.post(
            "/api/v1/ai/chat",
            headers=hdrs,
            json={
                "message": "Explain this math equation step by step.",
                "attachment_ids": [att_id],
            },
        )
        assert r1.status_code == 200
        data1 = r1.json()
        assert data1["is_error"] is False
        assert "x = 3" in data1["content"]
        conv_id = data1["conversation_id"]

        # Verify vision payload included image_url
        first_call_msgs = mc.chat.completions.create.call_args_list[0].kwargs["messages"]
        user_content = first_call_msgs[-1]["content"]
        assert isinstance(user_content, list)
        assert any(part.get("type") == "image_url" for part in user_content)

        # Turn 2: Follow-up in same conversation
        r2 = client.post(
            "/api/v1/ai/chat",
            headers=hdrs,
            json={
                "conversation_id": conv_id,
                "message": "Check the answer by substituting back.",
            },
        )
        assert r2.status_code == 200
        assert r2.json()["is_error"] is False
        assert "10" in r2.json()["content"]


def test_visual_qa_provider_failure(hdrs):
    r_img = client.post(
        "/api/v1/ai/attachments/upload",
        headers=hdrs,
        files={"file": ("diagram.png", io.BytesIO(VALID_PNG), "image/png")},
    )
    att_id = r_img.json()["id"]

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.side_effect = RuntimeError("Vision upstream timeout")
        mock_cls.return_value = mc

        r = client.post(
            "/api/v1/ai/chat",
            headers=hdrs,
            json={
                "message": "Explain this diagram.",
                "attachment_ids": [att_id],
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["is_error"] is True
        assert body["status"] != "success"
