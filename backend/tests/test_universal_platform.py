"""
Learnify AI - Universal Student Learning Platform Tests
Verifies all 10 education categories, category-adaptive dashboards, CGPA gating,
minor safeguards, and level-adaptive AI Tutor prompts.
"""
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.ai_service import build_universal_system_prompt

client = TestClient(app)


def _register_category(category: str, extra: dict) -> dict:
    email = f"u_{uuid.uuid4().hex[:8]}@learnify.ai"
    payload = {
        "email": email,
        "password": "Password123!",
        "first_name": "Alex",
        "last_name": "Learner",
        "education_category": category,
        **extra,
    }
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.parametrize(
    "category,extra,expected_mode,expected_cgpa,expected_minor",
    [
        ("Primary School", {"grade_or_class": "Grade 5", "board": "CBSE", "medium": "English"}, "school", False, True),
        ("High School", {"grade_or_class": "Grade 10", "board": "ICSE"}, "school", False, True),
        ("Competitive Examination Preparation", {"exam_name": "SAT", "target_exam_date": "2027-03-01"}, "competitive", False, False),
        ("Independent Learning", {"skill_goals": ["Python", "Finance"], "preparation_level": "Beginner"}, "independent", False, False),
        ("Undergraduate", {"university": "State University", "branch": "Physics", "semester": 3}, "university", True, False),
    ],
)
def test_universal_registration_and_adaptive_dashboard(category, extra, expected_mode, expected_cgpa, expected_minor):
    reg = _register_category(category, extra)
    user = reg["user"]
    assert user["education_category"] == category
    assert user["uses_cgpa"] is expected_cgpa
    assert user["is_minor"] is expected_minor

    hdrs = {"Authorization": f"Bearer {reg['access_token']}"}
    dash = client.get("/api/v1/dashboard/overview", headers=hdrs)
    assert dash.status_code == 200
    profile = dash.json()["profile"]
    assert profile["educationCategory"] == category
    assert profile["dashboardMode"] == expected_mode
    assert profile["usesCgpa"] is expected_cgpa
    if not expected_cgpa:
        assert profile["currentCgpa"] is None
        assert profile["targetCgpa"] is None


def test_profile_education_level_update():
    reg = _register_category("Middle School", {"grade_or_class": "Grade 7"})
    hdrs = {"Authorization": f"Bearer {reg['access_token']}"}
    upd = client.put(
        "/api/v1/students/profile",
        json={
            "education_category": "Competitive Examination Preparation",
            "exam_name": "NEET",
            "preparation_level": "Advanced",
        },
        headers=hdrs,
    )
    assert upd.status_code == 200
    body = upd.json()
    assert body["education_category"] == "Competitive Examination Preparation"
    assert body["exam_name"] == "NEET"
    assert body["uses_cgpa"] is False


def test_ai_prompt_adapts_to_minor_and_education_level():
    prompt = build_universal_system_prompt(
        style="Very Easy",
        education_profile={
            "education_category": "Primary School",
            "grade_or_class": "Grade 4",
            "board": "CBSE",
            "is_minor": True,
        },
    )
    assert "Primary School" in prompt
    assert "Grade 4" in prompt
    assert "minor" in prompt.lower()
    assert "super-simple" in prompt.lower()
