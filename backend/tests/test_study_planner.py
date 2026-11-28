"""
Learnify AI - Intelligent Study Planner Tests
Covers daily/weekly/monthly generation, multiple education levels, unrealistic workload guard,
missed session recalculation preserving completed work, empty profile, and notification permissions.
"""
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _new_user(category: str = "High School") -> dict:
    email = f"plan_{uuid.uuid4().hex[:8]}@learnify.ai"
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Alex", "education_category": category},
    )
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_study_plan_generation_periods_and_unrealistic_workload():
    hdrs = _new_user("Middle School")

    # Unrealistic 20h/day request -> clamped to 8h/day with warning
    gen = client.post(
        "/api/v1/study-plans/generate",
        json={"period_type": "weekly", "daily_hours": 20.0, "subjects": ["Mathematics", "Science", "English"]},
        headers=hdrs,
    )
    assert gen.status_code == 200
    body = gen.json()
    assert body["daily_hours"] == 8.0
    assert body["workload_warning"] is not None
    assert body["total_sessions"] > 0
    subjects_used = {it["subject"] for it in body["items"]}
    assert "Mathematics" in subjects_used and "Science" in subjects_used


def test_missed_sessions_completed_topics_and_recalculate():
    hdrs = _new_user("Competitive Examination Preparation")

    gen = client.post(
        "/api/v1/study-plans/generate",
        json={"period_type": "daily", "daily_hours": 2.0, "subjects": ["Physics", "Chemistry"]},
        headers=hdrs,
    )
    assert gen.status_code == 200
    items = gen.json()["items"]
    assert len(items) >= 2

    # Mark 1st completed, 2nd missed
    c_resp = client.patch(f"/api/v1/study-plans/schedule/{items[0]['id']}", json={"status": "Completed"}, headers=hdrs)
    assert c_resp.status_code == 200
    m_resp = client.patch(f"/api/v1/study-plans/schedule/{items[1]['id']}", json={"status": "Missed"}, headers=hdrs)
    assert m_resp.status_code == 200

    # Recalculate: Completed preserved, Missed rescheduled to Pending
    rec = client.post("/api/v1/study-plans/recalculate", json={"daily_hours": 1.5}, headers=hdrs)
    assert rec.status_code == 200
    assert rec.json()["rescheduled_count"] >= 1

    sched = client.get("/api/v1/study-plans/schedule", headers=hdrs).json()["items"]
    completed_ids = {it["id"] for it in sched if it["status"] == "Completed"}
    assert items[0]["id"] in completed_ids


def test_goals_empty_profile_and_notification_permission():
    hdrs = _new_user("Independent Learning")

    # Goal creation
    g = client.post(
        "/api/v1/study-plans/goals",
        json={"title": "Learn Python Basics", "subject": "Programming", "daily_hours": 1.5},
        headers=hdrs,
    )
    assert g.status_code == 201

    # Generate monthly plan with empty explicit subjects
    m = client.post("/api/v1/study-plans/generate", json={"period_type": "monthly"}, headers=hdrs)
    assert m.status_code == 200
    assert m.json()["period_type"] == "monthly"

    # Disable study_reminders permission -> reminders/sync must NOT create notifications
    client.patch("/api/v1/students/preferences", json={"study_reminders": False}, headers=hdrs)
    rem = client.post("/api/v1/study-plans/reminders/sync", headers=hdrs)
    assert rem.status_code == 200
    assert rem.json()["permission_granted"] is False
    assert rem.json()["created"] == 0
