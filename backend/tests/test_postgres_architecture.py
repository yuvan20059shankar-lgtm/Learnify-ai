"""
Learnify AI 2.0 - PostgreSQL / SQLAlchemy Architecture, Relationships, Repository,
Organized v1 Routes, Auth/RBAC, and Failure Handling Tests (Isolated Test DB).
"""
import os
import tempfile
import uuid
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.ai_learning import AIConversation, AIMessage, Document, GeneratedNote
from app.models.ai_provider_setting import AIProviderSetting
from app.models.learning_brain import LearningMetrics, Recommendation
from app.models.quiz import QuizSession
from app.models.study_planner import StudyGoal, StudyScheduleItem
from app.models.user import User
from app.repositories.base import BaseRepository

# Separate isolated test database
_TMP_DB_FD, _TMP_DB_PATH = tempfile.mkstemp(prefix="learnify_test_", suffix=".db")
os.close(_TMP_DB_FD)
TEST_DATABASE_URL = f"sqlite:///{_TMP_DB_PATH}"

test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="module", autouse=True)
def setup_isolated_db():
    Base.metadata.create_all(bind=test_engine)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)
    test_engine.dispose()
    if os.path.exists(_TMP_DB_PATH):
        try:
            os.remove(_TMP_DB_PATH)
        except OSError:
            pass


client = TestClient(app)


def test_isolated_db_connection_and_relationships():
    with test_engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1

    db = TestingSessionLocal()
    try:
        uid = str(uuid.uuid4())
        user = User(id=uid, email=f"rel_{uid[:8]}@learnify.ai", hashed_password="hashed_pw_value", role="student")
        db.add(user)
        db.flush()

        # Conversation -> Message
        conv = AIConversation(user_id=uid, title="Calculus Help", mode="Step-by-Step")
        db.add(conv)
        db.flush()
        msg = AIMessage(conversation_id=conv.id, role="user", content="Explain derivatives")
        db.add(msg)

        # Document, Note, StudyGoal -> StudyScheduleItem, QuizSession, LearningMetrics, AIProviderSetting
        doc = Document(user_id=uid, filename="notes.pdf", file_type="pdf", file_path="/tmp/notes.pdf")
        note = GeneratedNote(user_id=uid, title="Derivatives", content_markdown="Power rule", style="Short")
        goal = StudyGoal(user_id=uid, title="Master Calculus", subject="Math")
        db.add_all([doc, note, goal])
        db.flush()

        item = StudyScheduleItem(user_id=uid, goal_id=goal.id, scheduled_date="2026-12-01", subject="Math", topic="Limits")
        quiz = QuizSession(user_id=uid, title="Calc Quiz", subject="Math", topic="Limits", score=4.0, accuracy_percent=80.0)
        metrics = LearningMetrics(user_id=uid, period_label="2026-W48")
        prov = AIProviderSetting(provider_id=f"testprov_{uid[:6]}", display_name="TestProv", default_model="m1", priority=10)
        db.add_all([item, quiz, metrics, prov])
        db.commit()

        db.refresh(conv)
        db.refresh(goal)
        assert len(conv.messages) == 1
        assert conv.messages[0].content == "Explain derivatives"
        assert len(goal.schedule_items) == 1
        assert goal.schedule_items[0].topic == "Limits"
    finally:
        db.close()


def test_repository_pagination_and_ownership():
    db = TestingSessionLocal()
    try:
        repo = BaseRepository(StudyGoal)
        u1 = str(uuid.uuid4())
        u2 = str(uuid.uuid4())
        db.add(User(id=u1, email=f"u1_{u1[:6]}@learnify.ai", hashed_password="x", role="student"))
        db.add(User(id=u2, email=f"u2_{u2[:6]}@learnify.ai", hashed_password="x", role="student"))
        db.commit()

        g1 = repo.create(db, {"user_id": u1, "title": "Goal 1", "subject": "Physics"})
        repo.create(db, {"user_id": u1, "title": "Goal 2", "subject": "Chemistry"})

        items, total = repo.list_paginated(db, user_id=u1, skip=0, limit=1)
        assert total == 2
        assert len(items) == 1

        # Ownership enforcement
        with pytest.raises(Exception):
            repo.get_owned(db, g1.id, u2)
    finally:
        db.close()


def test_organized_v1_endpoints_permissions_and_validation():
    email = f"v1_{uuid.uuid4().hex[:8]}@learnify.ai"
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Sam", "role": "student"},
    )
    assert r_reg.status_code == 201
    hdrs = {"Authorization": f"Bearer {r_reg.json()['access_token']}"}

    # Organized v1 endpoints
    for path in (
        "/api/v1/users/me",
        "/api/v1/profile",
        "/api/v1/chat/conversations?skip=0&limit=10",
        "/api/v1/planner/goals?skip=0&limit=10",
        "/api/v1/quizzes/attempts?skip=0&limit=10",
        "/api/v1/progress",
        "/api/v1/recommendations?skip=0&limit=10",
        "/api/v1/ai/providers/settings",
    ):
        resp = client.get(path, headers=hdrs)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"

    # RBAC: student cannot access /api/v1/users admin directory or update provider settings
    assert client.get("/api/v1/users", headers=hdrs).status_code == 403
    assert client.put("/api/v1/ai/providers/settings/openai", headers=hdrs, json={"priority": 2}).status_code == 403

    # Invalid pagination request -> 422
    assert client.get("/api/v1/planner/goals?limit=999", headers=hdrs).status_code == 422


def test_database_failure_health_degraded():
    with patch("app.main._check_database", return_value=False):
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.json()["status"] == "degraded"
        assert r.json()["database"] == "error"
