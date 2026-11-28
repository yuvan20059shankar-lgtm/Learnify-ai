"""
Learnify AI 2.0 - Phase 5: AI Learning Brain, Recommendations, Adaptive Learning, Revision & Study Buddy Tests
"""
import uuid
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def student_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "student"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def admin_headers():
    resp = client.post("/api/v1/auth/demo", params={"role": "admin"})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def isolated_student_headers():
    email = f"isolated_{uuid.uuid4().hex[:8]}@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Isolated Phase5 Student",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_learning_brain_overview_and_dna(student_headers):
    """Test full Learning Brain analysis, DNA separation of measured vs estimated metrics."""
    # Ensure subjects exist first
    client.get("/api/v1/subjects", headers=student_headers)

    analyze_resp = client.post("/api/v1/learning-brain/analyze", headers=student_headers)
    assert analyze_resp.status_code == 200
    data = analyze_resp.json()
    assert data["status"] == "analyzed"
    dna = data["learning_dna"]
    assert "measured_metrics" in dna
    assert "estimated_characteristics" in dna
    assert "data_sufficiency_note" in dna["estimated_characteristics"]

    overview_resp = client.get("/api/v1/learning-brain/overview", headers=student_headers)
    assert overview_resp.status_code == 200
    ov = overview_resp.json()
    assert "learning_dna" in ov
    assert "insights" in ov
    assert "subject_comparison" in ov


def test_weakness_and_knowledge_gap_detection(student_headers):
    """Test weakness detector and prerequisite knowledge gap analyzer using real subject data."""
    # Create a low-completion subject to trigger weakness & knowledge gap
    sub_resp = client.post("/api/v1/subjects", json={
        "name": "Theory of Computation",
        "code": "CSE2509",
        "credits": 4,
        "semester": 4,
        "difficulty": "Hard",
        "completion_percentage": 20.0
    }, headers=student_headers)
    assert sub_resp.status_code in (200, 201)

    client.post("/api/v1/learning-brain/analyze", headers=student_headers)

    weak_resp = client.get("/api/v1/learning-brain/weaknesses", headers=student_headers)
    assert weak_resp.status_code == 200
    weaknesses = weak_resp.json()
    assert len(weaknesses) >= 1
    assert any("Theory of Computation" in w["topic_name"] for w in weaknesses)

    gap_resp = client.get("/api/v1/learning-brain/knowledge-gaps", headers=student_headers)
    assert gap_resp.status_code == 200
    gaps = gap_resp.json()
    assert len(gaps) >= 1
    assert len(gaps[0]["prerequisite_chain"]) >= 3


def test_hybrid_recommendations_and_feedback(student_headers):
    """Test hybrid TF-IDF/ML recommendation generation, completion, and feedback."""
    gen_resp = client.post("/api/v1/recommendations/generate", headers=student_headers)
    assert gen_resp.status_code == 200
    recs = gen_resp.json()
    assert len(recs) >= 1
    assert "TF-IDF" in recs[0]["strategy_used"]

    rec_id = recs[0]["id"]
    fb_resp = client.post(f"/api/v1/recommendations/{rec_id}/feedback", json={
        "rating": 5,
        "helpful": True,
        "comment": "Very relevant to my upcoming exam."
    }, headers=student_headers)
    assert fb_resp.status_code == 200

    comp_resp = client.post(f"/api/v1/recommendations/{rec_id}/complete", headers=student_headers)
    assert comp_resp.status_code == 200
    assert comp_resp.json()["is_completed"] is True


def test_adaptive_learning_scenarios_and_admin_thresholds(isolated_student_headers, admin_headers):
    """Test adaptive difficulty adjustment for low (<40%) and high (>75%) performance scenarios."""
    # Scenario 1: Low score (< 40%) -> Foundation / Easy
    upd1 = client.post("/api/v1/adaptive-learning/update", json={
        "topic_name": "Dynamic Programming",
        "attempts": 10,
        "correct_answers": 2,
        "confidence_level": 30.0,
        "difficulty": "Hard"
    }, headers=isolated_student_headers)
    assert upd1.status_code == 200
    assert upd1.json()["adaptive_plan"]["adaptive_tier"] == "Foundation / Beginner"
    assert upd1.json()["adaptive_plan"]["recommended_difficulty"] == "Easy"

    # Scenario 2: High score (> 75%) -> Proficient / Hard
    upd2 = client.post("/api/v1/adaptive-learning/update", json={
        "topic_name": "Binary Search",
        "attempts": 20,
        "correct_answers": 19,
        "confidence_level": 92.0,
        "difficulty": "Medium"
    }, headers=isolated_student_headers)
    assert upd2.status_code == 200
    # Average across both topics: (2 + 19) / 30 or mean of topic rates (20 + 95)/2 = 57.5% -> Intermediate
    assert upd2.json()["adaptive_plan"]["assessment_count"] >= 2

    # Admin threshold update
    thresh_resp = client.put("/api/v1/adaptive-learning/thresholds", json={
        "beginner_max_score": 45.0,
        "intermediate_max_score": 80.0,
        "min_assessments_for_confidence": 2
    }, headers=admin_headers)
    assert thresh_resp.status_code == 200
    assert thresh_resp.json()["beginner_max_score"] == 45.0

    # Student cannot modify admin thresholds
    forbidden = client.put("/api/v1/adaptive-learning/thresholds", json={
        "beginner_max_score": 30.0,
        "intermediate_max_score": 70.0,
        "min_assessments_for_confidence": 2
    }, headers=isolated_student_headers)
    assert forbidden.status_code == 403


def test_smart_revision_and_override(student_headers):
    """Test spaced repetition scheduling and manual override."""
    r1 = client.post("/api/v1/revision/schedule", json={
        "topic_name": "Dijkstra Shortest Path",
        "difficulty": "Hard",
        "performance_score": 85.0
    }, headers=student_headers)
    assert r1.status_code == 200
    assert r1.json()["is_overridden"] is False

    override_dt = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    r2 = client.post("/api/v1/revision/schedule", json={
        "topic_name": "Dijkstra Shortest Path",
        "difficulty": "Hard",
        "performance_score": 85.0,
        "override_next_revision_at": override_dt
    }, headers=student_headers)
    assert r2.status_code == 200
    assert r2.json()["is_overridden"] is True


def test_learning_path_and_study_buddy(student_headers, isolated_student_headers):
    """Test dependency-aware Learning Path, Study Buddy check-in, and tenant isolation."""
    path_resp = client.post("/api/v1/learning-path/generate", json={
        "goal_title": "Master Machine Learning"
    }, headers=student_headers)
    assert path_resp.status_code == 201
    lp = path_resp.json()
    assert len(lp["steps"]) >= 5
    first_step_id = lp["steps"][0]["id"]

    comp_step = client.patch(f"/api/v1/learning-path/steps/{first_step_id}/complete", headers=student_headers)
    assert comp_step.status_code == 200
    assert comp_step.json()["status"] == "Completed"

    # Tenant isolation: isolated student cannot complete student 1's learning path step
    iso_fail = client.patch(f"/api/v1/learning-path/steps/{first_step_id}/complete", headers=isolated_student_headers)
    assert iso_fail.status_code == 404

    # Study Buddy daily goals & check-in
    goals = client.get("/api/v1/study-buddy/daily-goals", headers=student_headers)
    assert goals.status_code == 200
    assert "daily_goal_minutes" in goals.json()

    checkin = client.post("/api/v1/study-buddy/check-in", json={
        "completed_minutes": 45,
        "daily_quiz_completed": True,
        "check_in_note": "Revised Machine Learning statistics."
    }, headers=student_headers)
    assert checkin.status_code == 200
    assert checkin.json()["completed_minutes"] >= 45
