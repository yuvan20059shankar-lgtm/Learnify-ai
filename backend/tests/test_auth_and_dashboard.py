"""
Automated Pytest Suite for Phase 1 Authentication & Dashboard
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_and_health():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"


def test_demo_auth():
    response = client.get("/api/v1/auth/demo?role=student")
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "scholar@learnify.ai"
    assert data["user"]["role"] == "student"


def test_admin_demo_auth():
    response = client.get("/api/v1/auth/demo?role=admin")
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["role"] == "admin"
    assert data["user"]["email"] == "admin@learnify.ai"


def test_user_registration_and_login():
    import uuid
    unique_email = f"student_{uuid.uuid4().hex[:6]}@presidency.edu"
    payload = {
        "email": unique_email,
        "password": "strongPassword123!",
        "first_name": "Priya",
        "last_name": "Nair",
        "university": "Presidency University",
        "branch": "Computer Science & Engineering (CSE)",
        "semester": 4,
        "role": "student"
    }

    # Register
    reg_res = client.post("/api/v1/auth/register", json=payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == unique_email

    # Duplicate registration should fail
    dup_res = client.post("/api/v1/auth/register", json=payload)
    assert dup_res.status_code == 400

    # Login
    login_res = client.post("/api/v1/auth/login", json={
        "email": unique_email,
        "password": "strongPassword123!"
    })
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert "access_token" in login_data
    token = login_data["access_token"]

    # Verify /me with Bearer token
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["email"] == unique_email


def test_dashboard_overview():
    # Fetch demo token
    demo = client.get("/api/v1/auth/demo")
    token = demo.json()["access_token"]

    res = client.get("/api/v1/dashboard/overview", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert "stats" in data
    assert "studyGoal" in data["stats"]
    assert "productivity" in data["stats"]
    assert "weeklyTrend" in data
    assert len(data["weeklyTrend"]) == 7
    assert "aiData" in data
