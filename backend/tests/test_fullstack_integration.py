"""
Learnify AI 2.0 - Full-Stack End-to-End API Integration Tests
Covers:
- Registration & Login
- Dashboard data loading (/api/v1/profile/dashboard)
- AI Tutor messaging & conversation persistence (/api/v1/ai/chat, /api/v1/chat/conversations)
- Study goal & task creation/completion (/api/v1/tasks, /api/v1/planner/goals)
- Notes management (/api/v1/notes)
- Document upload & listing (/api/v1/documents/upload, /api/v1/documents)
- Quiz creation & submission (/api/v1/questions/quizzes/create, /submit, /api/v1/quizzes/attempts)
- Progress retrieval (/api/v1/progress, /api/v1/learning-brain/overview)
- Logout & protected session revocation
"""
import io
from types import SimpleNamespace
import uuid
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-e2e-key-1234567890")


def _mock_ai(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
    )


def test_full_stack_student_workflow():
    # 1. Registration & Login
    email = f"e2e_{uuid.uuid4().hex[:8]}@learnify.ai"
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
            "full_name": "Riya Sharma",
            "education_category": "High School",
            "preferred_language": "English",
        },
    )
    assert r_reg.status_code == 201
    r_login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass1"})
    assert r_login.status_code == 200
    token = r_login.json()["access_token"]
    refresh = r_login.json()["refresh_token"]
    hdrs = {"Authorization": f"Bearer {token}"}

    # 2. Dashboard data loading
    r_dash = client.get("/api/v1/profile/dashboard", headers=hdrs)
    assert r_dash.status_code == 200
    assert "stats" in r_dash.json()

    # 3. AI Tutor messaging & conversation persistence
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai("Photosynthesis converts light into chemical energy.")
        mock_cls.return_value = mc
        r_chat = client.post("/api/v1/ai/chat", headers=hdrs, json={"message": "Explain photosynthesis."})
        assert r_chat.status_code == 200
        assert "Photosynthesis" in r_chat.json()["content"]

    r_convs = client.get("/api/v1/chat/conversations", headers=hdrs)
    assert r_convs.status_code == 200
    assert r_convs.json()["total"] >= 1

    # 4. Study task creation & completion
    r_task = client.post(
        "/api/v1/tasks",
        headers=hdrs,
        json={"title": "Review Biology Chapter 1", "priority": "High", "estimated_minutes": 30},
    )
    assert r_task.status_code in (200, 201)
    task_id = r_task.json()["id"]
    assert client.patch(f"/api/v1/tasks/{task_id}/complete", headers=hdrs).status_code == 200
    assert client.get("/api/v1/planner/goals", headers=hdrs).status_code == 200

    # 5. Notes management
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai("# Photosynthesis Notes\n- Chlorophyll absorbs light.")
        mock_cls.return_value = mc
        r_note = client.post(
            "/api/v1/notes/generate",
            headers=hdrs,
            json={"topic": "Photosynthesis", "style": "Short revision notes"},
        )
        assert r_note.status_code in (200, 201)
        note_id = r_note.json()["id"]
    assert client.get("/api/v1/notes", headers=hdrs).status_code == 200
    assert client.delete(f"/api/v1/notes/{note_id}", headers=hdrs).status_code in (200, 204)

    # 6. Document upload & listing
    r_doc = client.post(
        "/api/v1/documents/upload",
        headers=hdrs,
        files={"file": ("bio_notes.txt", io.BytesIO(b"Light-dependent reactions occur in thylakoids."), "text/plain")},
    )
    assert r_doc.status_code in (200, 201)
    assert client.get("/api/v1/documents", headers=hdrs).status_code == 200

    # 7. Quiz creation, submission & attempt history
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai(
            '[{"question_text": "Where does photosynthesis occur?", "options": ["Chloroplast", "Mitochondria", "Nucleus", "Ribosome"], "correct_answer": "Chloroplast", "explanation": "Chloroplasts contain chlorophyll."}]'
        )
        mock_cls.return_value = mc
        r_q = client.post(
            "/api/v1/questions/quizzes/create",
            headers=hdrs,
            json={"topic": "Photosynthesis", "question_type": "MCQ", "num_questions": 1},
        )
        assert r_q.status_code in (200, 201)
        quiz_id = r_q.json()["quiz_id"]
        r_sub = client.post(
            f"/api/v1/questions/quizzes/{quiz_id}/submit",
            headers=hdrs,
            json={"answers": {"0": "Chloroplast"}, "time_taken_seconds": 15},
        )
        assert r_sub.status_code == 200

    r_hist = client.get("/api/v1/quizzes/attempts", headers=hdrs)
    assert r_hist.status_code == 200
    assert r_hist.json()["total"] >= 1

    # 8. Progress retrieval
    assert client.get("/api/v1/progress", headers=hdrs).status_code == 200
    assert client.get("/api/v1/learning-brain/overview", headers=hdrs).status_code == 200

    # 9. Logout & session revocation
    assert client.post("/api/v1/auth/logout", headers=hdrs, json={"refresh_token": refresh}).status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401
