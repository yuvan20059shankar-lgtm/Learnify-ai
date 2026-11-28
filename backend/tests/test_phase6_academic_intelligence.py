"""
Learnify AI 2.0 - Phase 6: Academic Performance Prediction, ML Training, What-If Simulator & Risk Analysis Tests
"""
import uuid
import io
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def student_headers():
    email = f"phase6_{uuid.uuid4().hex[:8]}@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Phase6 Student",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def other_student_headers():
    email = f"other6_{uuid.uuid4().hex[:8]}@learnify.ai"
    client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Password123!",
        "full_name": "Other Student",
        "role": "student"
    })
    resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_academic_data_entry_csv_and_cgpa(student_headers, other_student_headers):
    """Test manual academic record entry, editing, CSV import, credit-weighted CGPA, and tenant isolation."""
    # 1. Manual entry
    r1 = client.post("/api/v1/academic/results", json={
        "semester": 1,
        "subject_name": "Algorithms",
        "subject_code": "CSE2503",
        "credits": 4.0,
        "internal_marks": 88.0,
        "midterm_marks": 85.0,
        "endterm_marks": 90.0,
        "assignment_marks": 92.0,
        "quiz_marks": 85.0,
        "previous_semester_gpa": 8.5,
        "previous_cgpa": 8.5
    }, headers=student_headers)
    assert r1.status_code == 201
    rec_id = r1.json()["id"]
    assert r1.json()["grade_point"] >= 8.0

    # 2. Edit record
    upd = client.put(f"/api/v1/academic/results/{rec_id}", json={
        "endterm_marks": 95.0,
        "verified_by_student": True
    }, headers=student_headers)
    assert upd.status_code == 200

    # 3. Tenant isolation: other student cannot edit
    iso = client.put(f"/api/v1/academic/results/{rec_id}", json={"endterm_marks": 10.0}, headers=other_student_headers)
    assert iso.status_code == 404

    # 4. CSV import (5 more records -> total 6 records for ML training)
    csv_content = (
        "semester,subject_name,subject_code,credits,internal_marks,midterm_marks,endterm_marks,assignment_marks,quiz_marks\n"
        "1,Discrete Math,MAT2605,4,82,78,84,85,80\n"
        "2,Operating Systems,CSE2260,4,75,70,74,80,72\n"
        "2,Computer Networks,CSE2264,3,80,76,82,84,78\n"
        "3,Database Systems,CSE2504,4,90,88,92,94,90\n"
        "3,Theory of Computation,CSE2509,4,42,38,40,45,35\n"
    )
    csv_resp = client.post(
        "/api/v1/academic/results/import-csv",
        files={"file": ("grades.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        headers=student_headers
    )
    assert csv_resp.status_code == 200
    assert csv_resp.json()["imported_count"] == 5

    # 5. Credit-weighted CGPA prediction before ML training
    pred_before = client.post("/api/v1/academic/predict/cgpa", json={
        "hypothetical_courses": [{"subject_name": "ML", "credits": 4.0, "grade_point": 9.0}],
        "target_cgpa": 8.5
    }, headers=student_headers)
    assert pred_before.status_code == 200
    assert pred_before.json()["mathematical_projected_cgpa"] > 0
    assert pred_before.json()["is_insufficient_ml_data"] is True


def test_ml_training_evaluation_and_prediction(student_headers):
    """Test insufficient-data guard, full ML model training (LR, RF, GB, DT, KMeans), and predictions."""
    # Insufficient data check (< 6 records)
    insufficient = client.post("/api/v1/academic/ml/train", headers=student_headers)
    assert insufficient.status_code == 200
    assert insufficient.json()["status"] == "insufficient_real_data"

    # Import 7 chronological records
    csv_content = (
        "semester,subject_name,credits,internal_marks,midterm_marks,endterm_marks,assignment_marks,quiz_marks\n"
        "1,Math 1,4,85,82,88,90,84\n"
        "1,Programming,4,90,88,92,95,90\n"
        "2,Data Structures,4,80,78,84,82,79\n"
        "2,Digital Logic,3,72,70,75,74,70\n"
        "3,Algorithms,4,88,85,90,88,86\n"
        "3,Operating Systems,4,65,60,62,68,58\n"
        "4,Theory of Computation,4,45,42,40,48,38\n"
    )
    client.post(
        "/api/v1/academic/results/import-csv",
        files={"file": ("ml_data.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        headers=student_headers
    )

    # Train all 5 ML models
    train_resp = client.post("/api/v1/academic/ml/train", headers=student_headers)
    assert train_resp.status_code == 200
    tdata = train_resp.json()
    assert tdata["status"] == "trained"
    model_names = [m["model_name"] for m in tdata["models"]]
    assert "Linear Regression" in model_names
    assert "Random Forest Regressor" in model_names
    assert "Gradient Boosting Regressor" in model_names
    assert "Decision Tree Classifier" in model_names
    assert "K-Means Clustering" in model_names

    # Verify persisted metadata with MAE, RMSE, R2, Accuracy, F1, Confusion Matrix
    meta_resp = client.get("/api/v1/academic/ml/metadata", headers=student_headers)
    assert meta_resp.status_code == 200
    assert len(meta_resp.json()) == 5

    # Now predict CGPA -> should include both mathematical projection and ML prediction
    cgpa_resp = client.post("/api/v1/academic/predict/cgpa", json={"target_cgpa": 9.0}, headers=student_headers)
    assert cgpa_resp.status_code == 200
    assert cgpa_resp.json()["ml_predicted_cgpa"] is not None
    assert cgpa_resp.json()["is_insufficient_ml_data"] is False


def test_simulator_risk_subject_and_improvement_plan(student_headers):
    """Test What-If simulator, subject prediction, academic risk early warnings, and Phase 5 integration."""
    # Add low-performing subject
    client.post("/api/v1/academic/results", json={
        "semester": 4,
        "subject_name": "Compiler Design",
        "credits": 4.0,
        "internal_marks": 35.0,
        "midterm_marks": 32.0,
        "endterm_marks": 38.0,
        "quiz_marks": 30.0,
        "backlog_status": True
    }, headers=student_headers)

    # 1. What-If Simulator
    sim = client.post("/api/v1/academic/simulator", json={
        "scenario_name": "Target 9.0 Sprint",
        "target_cgpa": 9.0,
        "courses": [
            {"subject_name": "Machine Learning", "credits": 4.0, "internal_marks": 92, "midterm_marks": 90, "endterm_marks": 94, "assignment_marks": 95, "quiz_marks": 90}
        ]
    }, headers=student_headers)
    assert sim.status_code == 200
    assert sim.json()["estimated_semester_gpa"] >= 9.0

    # 2. Subject-wise prediction
    sub_pred = client.post("/api/v1/academic/predict/subject", json={"subject_name": "Compiler Design"}, headers=student_headers)
    assert sub_pred.status_code == 200
    assert sub_pred.json()["estimated_next_score"] is not None
    assert len(sub_pred.json()["uncertainty_range"]) == 2

    # 3. Risk Analysis
    risk = client.get("/api/v1/academic/risk-analysis", headers=student_headers)
    assert risk.status_code == 200
    assert risk.json()["risk_count"] >= 1

    # 4. Performance Trends & Improvement Plan
    trends = client.get("/api/v1/academic/performance-trends", headers=student_headers)
    assert trends.status_code == 200
    assert trends.json()["total_records"] >= 1

    plan = client.get("/api/v1/academic/improvement-plan", headers=student_headers)
    assert plan.status_code == 200
    assert plan.json()["total_action_items"] >= 1
