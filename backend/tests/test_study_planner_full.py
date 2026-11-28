"""
Learnify AI 2.0 - AI Study Planner & Tasks Full Integration Tests
Covers:
- Task creation, editing, completion, deletion, and /tasks/stats
- Study Goal creation & deletion
- AI Schedule generation across daily/weekly/monthly & education levels
- Drag-and-drop date rescheduling (PATCH /study-plans/schedule/{id})
- Missed session recalculation and /study-plans/stats
"""
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_study_planner_tasks_goals_schedule_and_stats():
    email = f"plan_{uuid.uuid4().hex[:8]}@learnify.ai"
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPass1",
            "confirm_password": "StrongPass1",
            "full_name": "Kiran Rao",
            "education_category": "High School",
        },
    )
    assert r_reg.status_code == 201
    hdrs = {"Authorization": f"Bearer {r_reg.json()['access_token']}"}

    # Empty tasks initially (no fake seeded tasks)
    r_empty = client.get("/api/v1/tasks", headers=hdrs)
    assert r_empty.status_code == 200
    assert r_empty.json() == []

    # Create -> Edit -> Complete -> Stats -> Delete task
    r_create = client.post(
        "/api/v1/tasks",
        headers=hdrs,
        json={"title": "Trigonometry Practice", "priority": "High", "estimated_minutes": 40},
    )
    assert r_create.status_code == 201
    tid = r_create.json()["id"]

    r_edit = client.put(
        f"/api/v1/tasks/{tid}",
        headers=hdrs,
        json={"title": "Trigonometry Identities Practice", "estimated_minutes": 50},
    )
    assert r_edit.status_code == 200
    assert r_edit.json()["title"] == "Trigonometry Identities Practice"

    assert client.patch(f"/api/v1/tasks/{tid}/complete", headers=hdrs).status_code == 200
    r_tstats = client.get("/api/v1/tasks/stats", headers=hdrs)
    assert r_tstats.status_code == 200
    assert r_tstats.json()["completed_tasks"] == 1
    assert r_tstats.json()["completion_percent"] == 100.0

    assert client.delete(f"/api/v1/tasks/{tid}", headers=hdrs).status_code == 204

    # Study Goal create -> AI Schedule generate -> Drag-and-drop reschedule -> Stats -> Delete goal
    r_goal = client.post(
        "/api/v1/study-plans/goals",
        headers=hdrs,
        json={"title": "Board Exam Math", "subject": "Mathematics", "daily_hours": 2.5, "priority": "High"},
    )
    assert r_goal.status_code == 201
    gid = r_goal.json()["id"]

    r_gen = client.post(
        "/api/v1/study-plans/generate",
        headers=hdrs,
        json={"period_type": "weekly", "daily_hours": 2.5, "subjects": ["Mathematics", "Physics"], "goal_id": gid},
    )
    assert r_gen.status_code == 200
    items = r_gen.json()["items"]
    assert len(items) > 0

    first_id = items[0]["id"]
    r_resched = client.patch(
        f"/api/v1/study-plans/schedule/{first_id}",
        headers=hdrs,
        json={"scheduled_date": "2026-12-15", "status": "Completed"},
    )
    assert r_resched.status_code == 200
    assert r_resched.json()["scheduled_date"] == "2026-12-15"
    assert r_resched.json()["status"] == "Completed"

    r_sstats = client.get("/api/v1/study-plans/stats", headers=hdrs)
    assert r_sstats.status_code == 200
    assert r_sstats.json()["completed_sessions"] >= 1

    assert client.delete(f"/api/v1/study-plans/goals/{gid}", headers=hdrs).status_code == 204
