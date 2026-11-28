"""
Learnify AI - Question Generator & Interactive Quiz Engine Tests
Covers question types, difficulty/education adaptation, timed quiz creation (hidden answers),
automatic & AI-assisted evaluation, performance history, Learning Brain updates, and provider failures.
"""
import json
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
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-quiz-key-1234567890")


@pytest.fixture
def hdrs():
    email = f"quiz_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Leo", "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _mock_ai(text: str):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
    )


def test_question_types_quiz_hidden_answers_scoring_and_history(hdrs):
    meta = client.get("/api/v1/questions/meta")
    assert meta.status_code == 200
    assert len(meta.json()["question_types"]) == 10
    assert len(meta.json()["difficulties"]) == 5

    sample_mcqs = json.dumps([
        {
            "question_type": "MCQ",
            "difficulty": "Easy",
            "topic": "Fractions",
            "question_text": "What is 1/2 + 1/4?",
            "options": ["3/4", "1/2", "2/6", "1/4"],
            "hint": "Use common denominator 4.",
            "correct_answer": "3/4",
            "explanation": "1/2 = 2/4, so 2/4 + 1/4 = 3/4.",
        },
        {
            "question_type": "True or False",
            "difficulty": "Easy",
            "topic": "Fractions",
            "question_text": "2/4 is equivalent to 1/2.",
            "options": ["True", "False"],
            "hint": "Divide numerator and denominator by 2.",
            "correct_answer": "True",
            "explanation": "2/4 simplifies to 1/2.",
        },
    ])

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai(sample_mcqs)
        mock_cls.return_value = mc

        # 1. Create timed quiz -> answers & explanations must be hidden
        qz = client.post(
            "/api/v1/questions/quizzes/create",
            json={
                "subject": "Mathematics",
                "topic": "Fractions",
                "question_type": "MCQ",
                "difficulty": "Easy",
                "education_level": "Middle school",
                "count": 2,
                "time_limit_minutes": 10,
                "marks_per_question": 2.0,
            },
            headers=hdrs,
        )
        assert qz.status_code == 201
        qbody = qz.json()
        quiz_id = qbody["quiz_id"]
        assert "expires_at" in qbody
        for q in qbody["questions"]:
            assert "correct_answer" not in q
            assert "explanation" not in q

        # 2. Submit quiz answers
        sub = client.post(
            f"/api/v1/questions/quizzes/{quiz_id}/submit",
            json={"answers": {"1": "3/4", "2": "False"}},
            headers=hdrs,
        )
        assert sub.status_code == 200
        res = sub.json()
        assert res["score"] == 2.0
        assert res["total_marks"] == 4.0
        assert res["accuracy_percent"] == 50.0
        assert res["time_taken_seconds"] >= 1
        assert len(res["evaluations"]) == 2

    # 3. Check performance history
    hist = client.get("/api/v1/questions/quizzes/history", headers=hdrs)
    assert hist.status_code == 200
    assert any(h["quiz_id"] == quiz_id for h in hist.json())


def test_subjective_ai_evaluation_and_provider_failure(hdrs, monkeypatch):
    subj_q = json.dumps([
        {
            "question_type": "Short Answer",
            "difficulty": "Intermediate",
            "topic": "Newton's Laws",
            "question_text": "Explain inertia in your own words.",
            "options": [],
            "hint": "Think about resistance to change in motion.",
            "correct_answer": "Inertia is an object's tendency to resist changes in its state of motion.",
            "explanation": "Newton's first law defines inertia.",
        }
    ])
    ai_eval = json.dumps({"marks_obtained": 4.0, "is_correct": True, "feedback": "Clear explanation of resistance to motion change."})

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.side_effect = [_mock_ai(subj_q), _mock_ai(ai_eval)]
        mock_cls.return_value = mc

        qz = client.post(
            "/api/v1/questions/quizzes/create",
            json={"subject": "Physics", "topic": "Newton's Laws", "question_type": "Short Answer", "count": 1, "marks_per_question": 5.0},
            headers=hdrs,
        )
        assert qz.status_code == 201
        quiz_id = qz.json()["quiz_id"]

        sub = client.post(
            f"/api/v1/questions/quizzes/{quiz_id}/submit",
            json={"answers": {"1": "Objects keep doing what they are doing unless a force acts on them."}},
            headers=hdrs,
        )
        assert sub.status_code == 200
        assert sub.json()["score"] == 4.0

    # AI provider failure -> 503 (never fake hardcoded questions)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ol:
        mock_ol.return_value = {"cli_installed": False, "server_running": False, "models": [], "setup_instructions": "Install Ollama"}
        fail = client.post("/api/v1/questions/generate", json={"subject": "History", "topic": "World War I"}, headers=hdrs)
        assert fail.status_code == 503


def test_quizzes_endpoints_adaptive_improve_and_auth(hdrs):
    # Invalid Bearer token -> 401
    bad_hdrs = {"Authorization": "Bearer invalid-token"}
    assert client.get("/api/v1/quizzes", headers=bad_hdrs).status_code == 401
    assert client.post("/api/v1/questions/generate", json={"subject": "Math", "topic": "Algebra"}, headers=bad_hdrs).status_code == 401

    ar_q = json.dumps([
        {
            "question_type": "Assertion and Reason",
            "difficulty": "Intermediate",
            "topic": "Photosynthesis",
            "question_text": "Assertion (A): Chlorophyll absorbs red and blue light. Reason (R): Green light is mostly reflected.",
            "options": [
                "Both A and R are true, and R is the correct explanation of A",
                "Both A and R are true, but R is not the correct explanation of A",
                "A is true, but R is false",
                "A is false, but R is true",
            ],
            "hint": "Think about why leaves look green.",
            "correct_answer": "Both A and R are true, but R is not the correct explanation of A",
            "explanation": "Both statements are true, though reflection of green light does not explain red/blue absorption.",
        }
    ])

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = _mock_ai(ar_q)
        mock_cls.return_value = mc

        # Generate questions directly
        gen = client.post(
            "/api/v1/questions/generate",
            json={
                "subject": "Biology",
                "topic": "Photosynthesis",
                "question_type": "Assertion and Reason",
                "difficulty": "Adaptive",
                "education_level": "High school",
                "count": 1,
            },
            headers=hdrs,
        )
        assert gen.status_code == 201
        qid = gen.json()[0]["id"]

        # Improve question (explain + similar)
        exp = client.post(f"/api/v1/questions/{qid}/improve", json={"action": "explain"}, headers=hdrs)
        assert exp.status_code == 200
        assert "content" in exp.json()

        sim = client.post(f"/api/v1/questions/{qid}/improve", json={"action": "similar"}, headers=hdrs)
        assert sim.status_code == 200
        assert "question" in sim.json()

        # Create quiz via POST /api/v1/quizzes
        qz = client.post(
            "/api/v1/quizzes",
            json={"subject": "Biology", "topic": "Photosynthesis", "question_type": "Assertion and Reason", "difficulty": "Adaptive", "count": 1},
            headers=hdrs,
        )
        assert qz.status_code == 201
        quiz_id = qz.json()["quiz_id"]

        # Auto-save answers
        sv = client.patch(
            f"/api/v1/quizzes/{quiz_id}/answers",
            json={"answers": {"1": "Both A and R are true, but R is not the correct explanation of A"}},
            headers=hdrs,
        )
        assert sv.status_code == 200
        assert sv.json()["saved_count"] == 1

        # Submit via /api/v1/quizzes/{id}/submit
        sub = client.post(
            f"/api/v1/quizzes/{quiz_id}/submit",
            json={"answers": {"1": "Both A and R are true, but R is not the correct explanation of A"}},
            headers=hdrs,
        )
        assert sub.status_code == 200
        assert sub.json()["accuracy_percent"] == 100.0
        assert sub.json()["correct_count"] == 1
        assert sub.json()["unanswered_count"] == 0

    # List, attempts, performance, detail
    assert client.get("/api/v1/quizzes", headers=hdrs).status_code == 200
    assert client.get("/api/v1/quizzes/attempts", headers=hdrs).json()["total"] >= 1
    perf = client.get("/api/v1/quizzes/performance", headers=hdrs)
    assert perf.status_code == 200
    assert perf.json()["completed_quizzes"] >= 1
    assert client.get(f"/api/v1/quizzes/{quiz_id}", headers=hdrs).status_code == 200

    # Cross-user ownership -> 404
    other_email = f"otherq_{uuid.uuid4().hex[:8]}@learnify.ai"
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": other_email, "password": "Password123!", "first_name": "Mia", "education_category": "College"},
    )
    other_hdrs = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
    assert client.get(f"/api/v1/quizzes/{quiz_id}", headers=other_hdrs).status_code == 404
    assert client.post(f"/api/v1/questions/{qid}/improve", json={"action": "explain"}, headers=other_hdrs).status_code == 404
