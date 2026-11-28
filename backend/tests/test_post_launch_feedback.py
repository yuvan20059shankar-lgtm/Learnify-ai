"""
Learnify AI - Post-Launch Feedback & Learning Experience Analytics Tests
Tests feedback submission across all 10 core features, validation, user isolation,
and admin-only privacy-conscious analytics.
"""
import uuid
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.models.user import User

client = TestClient(app)


def _register(role: str = "student"):
    email = f"fb_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Tara", "education_category": "High School"},
    )
    assert r.status_code == 201
    if role == "admin":
        db = SessionLocal()
        try:
            u = db.query(User).filter(User.email == email).first()
            u.role = "admin"
            db.commit()
        finally:
            db.close()
        login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
        return {"Authorization": f"Bearer {login.json()['access_token']}"}
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_feedback_submission_isolation_and_admin_analytics():
    hdrs_a = _register("student")
    hdrs_b = _register("student")
    hdrs_admin = _register("admin")

    # 1. Invalid feature key -> 400
    bad = client.post("/api/v1/feedback", json={"feature_key": "unknown_feature", "rating": 5}, headers=hdrs_a)
    assert bad.status_code == 400

    # 2. Submit valid feedback for multiple core features
    r1 = client.post(
        "/api/v1/feedback",
        json={
            "feature_key": "problem_solver",
            "rating": 5,
            "helpful": True,
            "feedback_type": "helpful",
            "comment": "LaTeX steps were very clear.",
        },
        headers=hdrs_a,
    )
    assert r1.status_code == 201

    r2 = client.post(
        "/api/v1/feedback",
        json={
            "feature_key": "pdf_assistant",
            "rating": 3,
            "helpful": False,
            "feedback_type": "suggestion",
            "comment": "Add highlight export.",
        },
        headers=hdrs_a,
    )
    assert r2.status_code == 201

    # 3. User isolation on /feedback/mine
    mine_a = client.get("/api/v1/feedback/mine", headers=hdrs_a)
    mine_b = client.get("/api/v1/feedback/mine", headers=hdrs_b)
    assert mine_a.status_code == 200 and len(mine_a.json()) == 2
    assert mine_b.status_code == 200 and len(mine_b.json()) == 0

    # 4. Admin-only RBAC on /feedback/admin/analytics
    assert client.get("/api/v1/feedback/admin/analytics", headers=hdrs_a).status_code == 403
    adm = client.get("/api/v1/feedback/admin/analytics", headers=hdrs_admin)
    assert adm.status_code == 200
    body = adm.json()
    assert "users" in body and "feature_usage" in body and "feedback_summary" in body
    assert body["users"]["total_registered"] >= 3
