"""
Comprehensive Pytest Suite for Phase 2: Database, APIs, Profiles, Subjects, Tasks, and Security
"""
import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def student_auth():
    """Create a unique student user and return token + headers."""
    email = f"student_{uuid.uuid4().hex[:8]}@presidency.edu"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "first_name": "Aditya",
        "last_name": "Kumar",
        "university": "Presidency University",
        "branch": "Computer Science & Engineering (CSE)",
        "semester": 4
    })
    token = reg.json()["access_token"]
    return {"token": token, "headers": {"Authorization": f"Bearer {token}"}, "email": email}


@pytest.fixture
def another_student_auth():
    """Create another student to verify cross-user resource isolation."""
    email = f"student_{uuid.uuid4().hex[:8]}@presidency.edu"
    reg = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "first_name": "Sneha",
        "last_name": "Sharma",
        "university": "Presidency University",
        "branch": "Electronics & Communication Engineering (ECE)",
        "semester": 4
    })
    token = reg.json()["access_token"]
    return {"token": token, "headers": {"Authorization": f"Bearer {token}"}, "email": email}


# ---------------- 1. Student Profile & Preferences Tests ----------------
def test_get_and_update_profile(student_auth):
    headers = student_auth["headers"]
    
    # 1. Fetch profile
    res = client.get("/api/v1/students/profile", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["first_name"] == "Aditya"
    assert data["university"] == "Presidency University"
    assert "current_cgpa" in data

    # 2. Update profile
    update_res = client.put("/api/v1/students/profile", json={
        "student_id": "PU2024CSE108",
        "current_cgpa": 8.95,
        "target_cgpa": 9.2,
        "preferred_study_hours": 5.0,
        "preferred_learning_style": "Practical Problem Solving"
    }, headers=headers)
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["student_id"] == "PU2024CSE108"
    assert updated["current_cgpa"] == 8.95
    assert updated["preferred_study_hours"] == 5.0


def test_get_and_update_preferences(student_auth):
    headers = student_auth["headers"]
    
    # 1. Fetch preferences
    res = client.get("/api/v1/students/preferences", headers=headers)
    assert res.status_code == 200
    pref = res.json()
    assert pref["theme"] == "dark"

    # 2. Update preferences
    update_res = client.patch("/api/v1/students/preferences", json={
        "theme": "light",
        "weekly_digest": False,
        "pomodoro_work_minutes": "30"
    }, headers=headers)
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["theme"] == "light"
    assert updated["weekly_digest"] is False


# ---------------- 2. Subject Management Tests ----------------
def test_subject_crud_and_isolation(student_auth, another_student_auth):
    headers = student_auth["headers"]
    other_headers = another_student_auth["headers"]

    # 1. Auto-seeding check
    res = client.get("/api/v1/subjects", headers=headers)
    assert res.status_code == 200
    subjects = res.json()
    assert len(subjects) >= 5

    # 2. Create custom subject
    new_sub = client.post("/api/v1/subjects", json={
        "name": "Cloud Computing & Distributed Systems",
        "code": "CSE3201",
        "credits": 4,
        "semester": 4,
        "difficulty": "Tough",
        "color": "#8b5cf6"
    }, headers=headers)
    assert new_sub.status_code == 201
    sub_id = new_sub.json()["id"]

    # 3. Update subject
    edit_res = client.put(f"/api/v1/subjects/{sub_id}", json={
        "completion_percentage": 50.0
    }, headers=headers)
    assert edit_res.status_code == 200
    assert edit_res.json()["completion_percentage"] == 50.0

    # 4. Cross-student access rejection (Student B cannot edit or delete Student A's subject)
    foreign_edit = client.put(f"/api/v1/subjects/{sub_id}", json={
        "completion_percentage": 99.0
    }, headers=other_headers)
    assert foreign_edit.status_code == 404

    foreign_del = client.delete(f"/api/v1/subjects/{sub_id}", headers=other_headers)
    assert foreign_del.status_code == 404

    # 5. Delete subject by owner
    del_res = client.delete(f"/api/v1/subjects/{sub_id}", headers=headers)
    assert del_res.status_code == 204


# ---------------- 3. Study Task Management Tests ----------------
def test_task_lifecycle_and_completion(student_auth, another_student_auth):
    headers = student_auth["headers"]
    other_headers = another_student_auth["headers"]

    # 1. Create Task
    task_res = client.post("/api/v1/tasks", json={
        "title": "Complete Machine Learning Gradient Descent Lab",
        "description": "Implement Batch and Stochastic GD from scratch in NumPy",
        "priority": "Critical",
        "estimated_minutes": 60
    }, headers=headers)
    assert task_res.status_code == 201
    task = task_res.json()
    task_id = task["id"]
    assert task["status"] == "Pending"
    assert task["priority"] == "Critical"

    # 2. Toggle Complete (awards XP)
    comp_res = client.patch(f"/api/v1/tasks/{task_id}/complete", headers=headers)
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "Completed"
    assert comp_res.json()["completed_at"] is not None

    # Verify XP increased
    prof_res = client.get("/api/v1/students/profile", headers=headers)
    assert prof_res.json()["xp_points"] > 0

    # 3. Cross-student task tampering rejection
    unauth_toggle = client.patch(f"/api/v1/tasks/{task_id}/complete", headers=other_headers)
    assert unauth_toggle.status_code == 404

    unauth_delete = client.delete(f"/api/v1/tasks/{task_id}", headers=other_headers)
    assert unauth_delete.status_code == 404

    # 4. Delete task by owner
    del_res = client.delete(f"/api/v1/tasks/{task_id}", headers=headers)
    assert del_res.status_code == 204


# ---------------- 4. Analytics & Notifications Tests ----------------
def test_analytics_and_notifications(student_auth):
    headers = student_auth["headers"]

    # Dashboard analytics
    dash_res = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash_res.status_code == 200
    data = dash_res.json()
    assert "total_study_hours" in data
    assert "completed_tasks_count" in data
    assert "average_attendance" in data

    # Study hours trend
    hours_res = client.get("/api/v1/analytics/study-hours", headers=headers)
    assert hours_res.status_code == 200
    assert len(hours_res.json()) == 7

    # Notifications
    notif_res = client.get("/api/v1/notifications", headers=headers)
    assert notif_res.status_code == 200
    notifs = notif_res.json()
    assert len(notifs) >= 1
    notif_id = notifs[0]["id"]

    # Mark notification as read
    read_res = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=headers)
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True


# ---------------- 5. Security & Unauthorized Access ----------------
def test_unauthorized_endpoints():
    # Bad token
    bad_headers = {"Authorization": "Bearer invalid_malformed_token"}
    res = client.get("/api/v1/students/profile", headers=bad_headers)
    assert res.status_code == 401

    res = client.put("/api/v1/students/profile", json={"first_name": "Hacker"}, headers=bad_headers)
    assert res.status_code == 401

    res = client.post("/api/v1/subjects", json={"name": "Hacked", "code": "HACK101"}, headers=bad_headers)
    assert res.status_code == 401
