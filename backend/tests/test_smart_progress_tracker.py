"""
Learnify AI - Phase 8: Smart Progress Tracker Tests
Tests real DB aggregations, topic mastery thresholds, date/subject filters,
user data isolation, AI insights generation, and provider failure handling.
"""
import json
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.academic import StudySession, StudyTask, Subject
from app.models.learning_brain import TopicPerformance
from app.models.quiz import QuizSession
from app.models.user import User
from app.services.ai.ai_manager import _INVALID_CREDENTIAL_PROVIDERS
from app.services.progress_tracker_service import compute_mastery_level

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-progress-key-1234567890")


def _register_user(name: str):
    email = f"prog_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": name, "education_category": "High School"},
    )
    assert r.status_code == 201
    return email, {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_mastery_level_thresholds():
    # Opening or 1 lucky attempt must never mark Mastered
    assert compute_mastery_level(0, 100.0) == "Beginner"
    assert compute_mastery_level(1, 100.0) == "Developing"
    assert compute_mastery_level(3, 68.0) == "Intermediate"
    assert compute_mastery_level(3, 85.0) == "Advanced"
    assert compute_mastery_level(5, 92.0) == "Mastered"


def test_smart_progress_real_data_filters_isolation_and_insights(monkeypatch):
    email_a, hdrs_a = _register_user("Alice")
    _, hdrs_b = _register_user("Bob")

    # 1. Fresh user -> zero progress, no fake numbers
    empty_res = client.get("/api/v1/analytics/smart-progress", headers=hdrs_a)
    assert empty_res.status_code == 200
    ov0 = empty_res.json()["overview"]
    assert ov0["has_progress_data"] is False
    assert ov0["total_study_hours"] == 0.0
    assert ov0["average_quiz_score"] is None

    # 2. Seed real records for Alice
    db = SessionLocal()
    try:
        alice = db.query(User).filter(User.email == email_a).first()
        sub = Subject(user_id=alice.id, name="Physics", code="PHY101", completion_percentage=60.0)
        db.add(sub)
        db.flush()

        db.add(StudyTask(user_id=alice.id, subject_id=sub.id, title="Solve kinematics", status="Completed"))
        db.add(StudyTask(user_id=alice.id, subject_id=sub.id, title="Read optics", status="Pending"))
        db.add(StudySession(user_id=alice.id, subject_id=sub.id, duration_minutes=90, date=datetime.now(timezone.utc)))
        db.add(TopicPerformance(
            user_id=alice.id,
            subject_id=sub.id,
            topic_name="Kinematics",
            attempts=5,
            correct_answers=5,
            accuracy_rate=95.0,
        ))
        db.add(TopicPerformance(
            user_id=alice.id,
            subject_id=sub.id,
            topic_name="Optics",
            attempts=2,
            correct_answers=1,
            accuracy_rate=50.0,
        ))
        db.add(QuizSession(
            user_id=alice.id,
            title="Physics: Kinematics",
            subject="Physics",
            topic="Kinematics",
            score=9.0,
            total_marks=10.0,
            accuracy_percent=90.0,
            status="submitted",
        ))
        db.commit()
    finally:
        db.close()

    # 3. Verify Alice's real progress + subject filter
    res_a = client.get("/api/v1/analytics/smart-progress", params={"days": 30, "subject": "Physics"}, headers=hdrs_a)
    assert res_a.status_code == 200
    body = res_a.json()
    assert body["overview"]["has_progress_data"] is True
    assert body["overview"]["total_study_hours"] == 1.5
    assert body["overview"]["average_quiz_score"] == 90.0
    assert body["overview"]["topics_completed"] == 1
    assert body["overview"]["topics_remaining"] == 1
    mastery_map = {t["topic_name"]: t["mastery_level"] for t in body["topic_mastery"]}
    assert mastery_map["Kinematics"] == "Mastered"
    assert mastery_map["Optics"] == "Developing"

    # 4. Verify Bob cannot see Alice's data (user isolation)
    res_b = client.get("/api/v1/analytics/smart-progress", headers=hdrs_b)
    assert res_b.status_code == 200
    assert res_b.json()["overview"]["total_study_hours"] == 0.0
    assert len(res_b.json()["topic_mastery"]) == 0

    # 5. AI Insights (mocked AI + 503 failure)
    ai_json = json.dumps({
        "summary": "Strong mastery in Kinematics (95%), revise Optics (50%).",
        "improving_areas": ["Kinematics"],
        "revision_priorities": ["Optics"],
        "next_goals": ["Complete Optics reading task"],
        "consistency_note": "1.5 hours logged.",
    })
    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=ai_json))],
            usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
        )
        mock_cls.return_value = mc

        ins = client.post("/api/v1/analytics/smart-progress/insights", json={"days": 30, "subject": "Physics"}, headers=hdrs_a)
        assert ins.status_code == 200
        assert "Kinematics" in ins.json()["insights"]["summary"]

    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ol:
        mock_ol.return_value = {"cli_installed": False, "server_running": False, "models": [], "setup_instructions": "Install Ollama"}
        fail = client.post("/api/v1/analytics/smart-progress/insights", json={"days": 30}, headers=hdrs_a)
        assert fail.status_code == 503
