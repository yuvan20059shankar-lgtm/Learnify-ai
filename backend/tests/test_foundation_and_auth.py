"""
Learnify AI 2.0 - Foundation, Auth, RBAC, Health, and AI Connectivity Tests
Covers:
- Root, /health, /api/v1/health, /ready, /docs, /redoc, /openapi.json
- Register, login, refresh token exchange, logout, /auth/me, invalid JWT rejection
- RBAC (student vs admin access on /ai/admin/test-connection/{provider_id})
- AI provider connectivity verification (/api/v1/ai/health)
"""
import uuid
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_readiness_and_api_docs():
    for path in ("/", "/health", "/api/health", "/api/v1/health"):
        r = client.get(path)
        assert r.status_code == 200
        if "health" in path:
            body = r.json()
            assert body["status"] == "healthy"
            assert body["database"] == "connected"

    r_ready = client.get("/api/v1/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["ready"] is True

    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"] == "Learnify AI 2.0"


def test_auth_lifecycle_refresh_logout_and_rbac():
    email = f"found_{uuid.uuid4().hex[:8]}@learnify.ai"
    password = "SecurePassword123!"

    # Register student
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "first_name": "Alex",
            "education_category": "High School",
            "role": "student",
        },
    )
    assert r_reg.status_code == 201
    reg_data = r_reg.json()
    assert reg_data["access_token"]
    assert reg_data["refresh_token"]
    student_headers = {"Authorization": f"Bearer {reg_data['access_token']}"}

    # Login
    r_login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r_login.status_code == 200
    assert r_login.json()["refresh_token"]

    # Me
    r_me = client.get("/api/v1/auth/me", headers=student_headers)
    assert r_me.status_code == 200
    assert r_me.json()["email"] == email

    # Invalid token rejected
    r_bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert r_bad.status_code == 401

    # Access token cannot be used as refresh token
    r_bad_refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": reg_data["access_token"]})
    assert r_bad_refresh.status_code == 401

    # Valid refresh token yields new token pair
    r_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": reg_data["refresh_token"]})
    assert r_ref.status_code == 200
    assert r_ref.json()["access_token"]
    assert r_ref.json()["refresh_token"]

    # RBAC: student blocked from admin endpoint
    r_rbac = client.post("/api/v1/ai/admin/test-connection/openai", headers=student_headers)
    assert r_rbac.status_code == 403

    # Logout
    r_logout = client.post("/api/v1/auth/logout", headers=student_headers)
    assert r_logout.status_code == 200
    assert r_logout.json()["status"] == "logged_out"


def test_ai_provider_connectivity_health():
    r_demo = client.get("/api/v1/auth/demo")
    assert r_demo.status_code == 200
    hdrs = {"Authorization": f"Bearer {r_demo.json()['access_token']}"}

    with patch("app.services.ai.provider_registry.provider_registry.list_verified_statuses") as mock_list:
        mock_list.return_value = [
            {
                "id": "openai",
                "name": "OpenAI",
                "configured": True,
                "reachable": True,
                "active": True,
                "default_model": "gpt-4o-mini",
                "health_message": "Connected",
            }
        ]
        r_health = client.get("/api/v1/ai/health", headers=hdrs)
        assert r_health.status_code == 200
        body = r_health.json()
        assert body["healthy"] is True
        assert body["active_provider"] == "openai"
