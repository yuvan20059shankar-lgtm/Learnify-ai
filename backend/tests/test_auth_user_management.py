"""
Learnify AI 2.0 - Production Authentication & User Management Tests
Covers:
- Registration (full name, confirm password, strong password, education level, preferred language)
- Duplicate registration prevention
- Login, wrong password, login rate limiting (429)
- Expired access tokens, refresh token rotation, logout & DB session revocation
- Google OAuth token verification & safe account linking (mocked tokeninfo)
- Profile view/update & password change (/api/v1/users/profile, /change-password)
- Student vs Admin RBAC and unauthorized requests
"""
from datetime import timedelta
import uuid
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from app.core.security import create_access_token
from app.main import app
from app.services.auth_service import _LOGIN_FAILURES

client = TestClient(app)


def test_registration_validation_and_duplicate():
    email = f"reg_{uuid.uuid4().hex[:8]}@learnify.ai"

    # Weak password rejected (422)
    r_weak = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "weak", "confirm_password": "weak", "full_name": "Test User"},
    )
    assert r_weak.status_code == 422

    # Password mismatch rejected (422)
    r_mismatch = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass1", "confirm_password": "StrongPass2", "full_name": "Test User"},
    )
    assert r_mismatch.status_code == 422

    # Valid registration succeeds (201)
    r_ok = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
            "full_name": "Maya Verma",
            "education_category": "High School",
            "preferred_language": "Hindi",
        },
    )
    assert r_ok.status_code == 201
    data = r_ok.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["first_name"] == "Maya"
    assert data["user"]["preferred_language"] == "Hindi"

    # Duplicate email rejected (400)
    r_dup = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass1", "confirm_password": "StrongPass1", "full_name": "Maya Verma"},
    )
    assert r_dup.status_code == 400


def test_login_rate_limit_expired_token_refresh_and_logout():
    email = f"auth_{uuid.uuid4().hex[:8]}@learnify.ai"
    _LOGIN_FAILURES.pop(email, None)

    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPass1", "confirm_password": "StrongPass1", "full_name": "Leo Khan"},
    )
    assert r_reg.status_code == 201
    user_id = r_reg.json()["user"]["id"]

    # Wrong password -> 401
    r_bad = client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword1"})
    assert r_bad.status_code == 401

    # Valid login -> 200
    r_login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass1"})
    assert r_login.status_code == 200
    access = r_login.json()["access_token"]
    refresh = r_login.json()["refresh_token"]
    hdrs = {"Authorization": f"Bearer {access}"}

    # Expired token -> 401
    expired = create_access_token(subject=user_id, role="student", expires_delta=timedelta(minutes=-5))
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Refresh token rotation -> 200, old refresh rejected afterwards
    r_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert r_ref.status_code == 200
    new_refresh = r_ref.json()["refresh_token"]
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401

    # Logout revokes session -> new_refresh rejected afterwards
    r_out = client.post("/api/v1/auth/logout", headers=hdrs, json={"refresh_token": new_refresh})
    assert r_out.status_code == 200
    assert r_out.json()["revoked_sessions"] >= 1
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401

    # Login rate limit -> 429 after 10 failures
    for _ in range(10):
        client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword1"})
    r_rl = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass1"})
    assert r_rl.status_code == 429
    _LOGIN_FAILURES.pop(email, None)


def test_google_oauth_linking_and_user_profile_rbac():
    email = f"oauth_{uuid.uuid4().hex[:8]}@gmail.com"
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "email": email,
        "email_verified": "true",
        "name": "Nora Patel",
        "given_name": "Nora",
        "family_name": "Patel",
    }

    with patch("app.services.auth_service.httpx.get", return_value=mock_resp):
        r_g1 = client.post("/api/v1/auth/google", json={"id_token": "valid-google-id-token-123"})
        assert r_g1.status_code == 200
        uid1 = r_g1.json()["user"]["id"]

        # Second Google login with same email links to existing account (no duplicate)
        r_g2 = client.post("/api/v1/auth/google", json={"id_token": "valid-google-id-token-123"})
        assert r_g2.status_code == 200
        assert r_g2.json()["user"]["id"] == uid1

    hdrs = {"Authorization": f"Bearer {r_g1.json()['access_token']}"}

    # Profile GET & PUT via /api/v1/users/profile
    assert client.get("/api/v1/users/profile", headers=hdrs).status_code == 200
    r_upd = client.put(
        "/api/v1/users/profile",
        headers=hdrs,
        json={
            "full_name": "Nora K. Patel",
            "education_category": "Undergraduate",
            "medium": "English",
            "learning_goals": ["Master Algorithms"],
        },
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["full_name"] == "Nora K. Patel"
    assert r_upd.json()["education_category"] == "Undergraduate"

    # RBAC: student blocked from admin routes; admin allowed
    assert client.get("/api/v1/users", headers=hdrs).status_code == 403
    admin_email = f"adm_{uuid.uuid4().hex[:8]}@learnify.ai"
    r_adm = client.post(
        "/api/v1/auth/register",
        json={"email": admin_email, "password": "StrongPass1", "confirm_password": "StrongPass1", "role": "admin"},
    )
    adm_hdrs = {"Authorization": f"Bearer {r_adm.json()['access_token']}"}
    assert client.get("/api/v1/users", headers=adm_hdrs).status_code == 200

    # Password change via /api/v1/users/change-password
    r_pw = client.put(
        "/api/v1/users/change-password",
        headers=adm_hdrs,
        json={"current_password": "StrongPass1", "new_password": "NewStrongPass2"},
    )
    assert r_pw.status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": admin_email, "password": "NewStrongPass2"}).status_code == 200
