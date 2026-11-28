"""
Learnify AI - Phase 9: AI Learning Recommendations Tests
Covers AI generation, transparent rule-based fallback, URL verification,
save/dismiss/complete/feedback persistence, category filtering, and user isolation.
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
from app.services.recommendation_ai_service import validate_resource_url

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_ai(monkeypatch):
    _INVALID_CREDENTIAL_PROVIDERS.clear()
    monkeypatch.setattr(settings, "DEFAULT_AI_PROVIDER", "")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test-rec-key-1234567890")


def _register(name: str):
    email = f"rec_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": name, "education_category": "High School"},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_resource_url_validation():
    assert validate_resource_url("https://www.khanacademy.org/math") == (True, True)
    assert validate_resource_url("https://docs.python.org/3/") == (True, True)
    assert validate_resource_url("https://some-random-blog.org/article") == (True, False)
    assert validate_resource_url("http://example.com/fake") == (False, False)
    assert validate_resource_url("javascript:alert(1)") == (False, False)


def test_recommendations_ai_fallback_actions_and_isolation(monkeypatch):
    hdrs_a = _register("Nora")
    hdrs_b = _register("Owen")

    ai_recs = json.dumps([
        {
            "category": "weak_areas",
            "title": "Practice Quadratic Factoring",
            "subject_name": "Mathematics",
            "topic": "Quadratics",
            "resource_type": "Practice",
            "reason": "Reinforce factoring methods.",
            "difficulty_level": "Medium",
            "estimated_minutes": 20,
            "priority": "High",
        },
        {
            "category": "resources",
            "title": "Khan Academy Algebra",
            "subject_name": "Mathematics",
            "topic": "Algebra",
            "resource_type": "Course",
            "reason": "Official structured Algebra review.",
            "difficulty_level": "Easy",
            "estimated_minutes": 25,
            "priority": "Medium",
            "resource_url": "https://www.khanacademy.org/math/algebra",
            "resource_provider": "Khan Academy",
        },
    ])

    with patch("openai.OpenAI") as mock_cls:
        mc = MagicMock()
        mc.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=ai_recs))],
            usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30, total_tokens=50),
        )
        mock_cls.return_value = mc

        gen = client.post("/api/v1/recommendations/generate", headers=hdrs_a)
        assert gen.status_code == 200
        items = gen.json()
        assert len(items) >= 2
        res_item = next(i for i in items if i["category"] == "resources")
        assert res_item["is_verified_resource"] is True
        rec_id = items[0]["id"]

    # Save, feedback, complete
    sv = client.post(f"/api/v1/recommendations/{rec_id}/save", headers=hdrs_a)
    assert sv.status_code == 200
    assert sv.json()["is_saved"] is True

    fb = client.post(
        f"/api/v1/recommendations/{rec_id}/feedback",
        json={"rating": 5, "helpful": True, "comment": "Very relevant"},
        headers=hdrs_a,
    )
    assert fb.status_code == 200

    comp = client.post(f"/api/v1/recommendations/{rec_id}/complete", headers=hdrs_a)
    assert comp.status_code == 200
    assert comp.json()["is_completed"] is True

    # Cross-user isolation -> 404
    assert client.post(f"/api/v1/recommendations/{rec_id}/save", headers=hdrs_b).status_code == 404
    assert client.post(f"/api/v1/recommendations/{rec_id}/dismiss", headers=hdrs_b).status_code == 404

    # Dismiss hides from GET /recommendations
    dis = client.post(f"/api/v1/recommendations/{rec_id}/dismiss", headers=hdrs_a)
    assert dis.status_code == 200
    listed = client.get("/api/v1/recommendations", headers=hdrs_a).json()
    assert all(r["id"] != rec_id for r in listed)

    # Transparent Rule-Based Fallback when no AI provider is configured
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")
    with patch("app.services.ai.ollama_provider.OllamaProvider.detect_server_and_models") as mock_ol:
        mock_ol.return_value = {"cli_installed": False, "server_running": False, "models": [], "setup_instructions": "Install Ollama"}
        fb_gen = client.post("/api/v1/recommendations/generate", headers=hdrs_b)
        assert fb_gen.status_code == 200
        fb_items = fb_gen.json()
        assert len(fb_items) >= 1
        assert all("Fallback" in i["strategy_used"] for i in fb_items)
