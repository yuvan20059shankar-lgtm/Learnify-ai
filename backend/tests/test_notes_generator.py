"""
Learnify AI - AI Notes Generator Comprehensive Tests
Covers topic/question/PDF note generation, education levels, styles, editing, search,
AI improvement, PDF export, Study Planner revision scheduling, and AI provider failure handling.
"""
import io
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import fitz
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
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-notes-key-1234567890")


@pytest.fixture
def hdrs():
    email = f"notes_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Nina", "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _mock_openai_resp(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=40, total_tokens=60),
    )


def test_notes_from_topic_question_edit_search_improve_pdf_and_schedule(hdrs):
    with patch("openai.OpenAI") as mock_cls:
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _mock_openai_resp(
            "# Photosynthesis\n\n## Key Concepts\nPlants convert sunlight into chemical energy."
        )
        mock_cls.return_value = mock_client

        # 1. Generate from topic
        r1 = client.post(
            "/api/v1/notes/generate",
            json={
                "subject": "Biology",
                "topic": "Photosynthesis",
                "style": "Beginner-friendly notes",
                "education_level": "Middle school",
            },
            headers=hdrs,
        )
        assert r1.status_code == 201
        note_id = r1.json()["id"]
        assert "Photosynthesis" in r1.json()["content_markdown"]

        # 2. Generate from specific question
        r2 = client.post(
            "/api/v1/notes/generate",
            json={
                "subject": "Physics",
                "question": "Why does a feather fall slower than a stone in air?",
                "style": "Short revision notes",
            },
            headers=hdrs,
        )
        assert r2.status_code == 201

        # 3. Search saved notes
        s = client.get("/api/v1/notes", params={"search": "Photosynthesis"}, headers=hdrs)
        assert s.status_code == 200
        assert any(n["id"] == note_id for n in s.json())

        # 4. Edit & Rename note
        upd = client.put(
            f"/api/v1/notes/{note_id}",
            json={"title": "Photosynthesis Mastery", "content_markdown": "# Updated Note\nEdited content."},
            headers=hdrs,
        )
        assert upd.status_code == 200
        assert upd.json()["title"] == "Photosynthesis Mastery"

        # 5. AI Improve note
        mock_client.chat.completions.create.return_value = _mock_openai_resp("# Simplified Note\nEasy words.")
        imp = client.post(f"/api/v1/notes/{note_id}/improve", json={"action": "simplify"}, headers=hdrs)
        assert imp.status_code == 200
        assert "Simplified Note" in imp.json()["content_markdown"]

        # 6. Export PDF
        pdf = client.get(f"/api/v1/notes/{note_id}/export-pdf", headers=hdrs)
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content[:4] == b"%PDF"

        # 7. Schedule Revision in Study Planner
        sched = client.post(f"/api/v1/notes/{note_id}/schedule-revision", headers=hdrs)
        assert sched.status_code == 200
        assert sched.json()["status"] == "scheduled"


def test_notes_from_uploaded_pdf_and_provider_failure(hdrs, monkeypatch):
    # Create real 2-page PDF
    pdf = fitz.open()
    for i in range(1, 3):
        page = pdf.new_page()
        page.insert_text((72, 72), f"Page {i}: Linear algebra eigenvalues and eigenvectors. " * 20)
    pdf_bytes = pdf.tobytes()
    pdf.close()

    with patch("openai.OpenAI") as mock_cls:
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _mock_openai_resp(
            "# Eigenvalues\nDerived from uploaded PDF (Page 1, Page 2)."
        )
        mock_cls.return_value = mock_client

        up = client.post(
            "/api/v1/notes/generate-from-file",
            data={"subject": "Mathematics", "topic": "Eigenvalues", "style": "Exam-oriented notes"},
            files={"file": ("linalg.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=hdrs,
        )
        assert up.status_code == 201
        assert "Eigenvalues" in up.json()["content_markdown"]

    # AI Provider failure when no provider configured -> 503 (never fake notes)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ol:
        mock_ol.return_value = {"cli_installed": False, "server_running": False, "models": [], "setup_instructions": "Install Ollama"}
        fail = client.post(
            "/api/v1/notes/generate",
            json={"subject": "History", "topic": "Industrial Revolution"},
            headers=hdrs,
        )
        assert fail.status_code == 503
