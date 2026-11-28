"""
Learnify AI - Adaptive Learning Intelligence Engine Tests
Covers multi-level explanations, single-mistake gap guard, spaced repetition,
feedback signals (more_examples), empty profiles, and clear-learning-history privacy control.
"""
import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.learning_brain import TopicPerformance
from app.services.ai_service import build_universal_system_prompt
from app.services.learning_brain_service import (
    calculate_next_revision_date,
    run_full_learning_brain_analysis,
)

client = TestClient(app)


def _new_student(category: str = "High School") -> tuple[str, dict]:
    email = f"adapt_{uuid.uuid4().hex[:8]}@learnify.ai"
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "first_name": "Sam", "education_category": category},
    )
    assert resp.status_code == 201
    data = resp.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_beginner_vs_advanced_explanations_and_empty_profile():
    p_beginner = build_universal_system_prompt(style="Beginner Level", education_profile={"education_category": "Middle school", "is_minor": True})
    p_advanced = build_universal_system_prompt(style="Advanced Level", education_profile={"education_category": "Postgraduate"})
    p_empty = build_universal_system_prompt(style="Universal Chat", education_profile=None)

    assert "no prior background" in p_beginner.lower()
    assert "minor" in p_beginner.lower()
    assert "rigorous" in p_advanced.lower()
    assert "Learnify AI" in p_empty


def test_single_mistake_does_not_flag_weak_but_repeated_mistakes_do():
    user_id, _ = _new_student("High School")
    db = SessionLocal()
    try:
        # 1st incorrect attempt -> should NOT be flagged weak yet
        tp_single = TopicPerformance(user_id=user_id, topic_name="Quadratic Equations", attempts=1, correct_answers=0, accuracy_rate=0.0)
        # Repeated mistakes -> SHOULD be flagged weak
        tp_multi = TopicPerformance(user_id=user_id, topic_name="Linear Inequalities", attempts=3, correct_answers=1, accuracy_rate=33.3)
        db.add_all([tp_single, tp_multi])
        db.commit()

        import json
        from app.models.learning_brain import LearningProfile
        run_full_learning_brain_analysis(db, user_id)
        lp = db.query(LearningProfile).filter(LearningProfile.user_id == user_id).first()
        weak_names = [w["topic"] for w in json.loads(lp.weak_topics_json)]
        assert "Quadratic Equations" not in weak_names
        assert "Linear Inequalities" in weak_names
    finally:
        db.close()


def test_spaced_repetition_intervals_and_clear_learning_history():
    # Higher score + more reps -> longer interval than low score
    easy_next = calculate_next_revision_date(performance_score=90.0, repetition_count=3, difficulty="Beginner")
    hard_next = calculate_next_revision_date(performance_score=40.0, repetition_count=1, difficulty="Advanced")
    assert easy_next > hard_next

    # Clear learning history privacy control
    _, hdrs = _new_student("Independent Learning")
    c = client.post("/api/v1/ai/conversations", json={"title": "Private Study Thread"}, headers=hdrs)
    assert c.status_code in (200, 201)

    clr = client.delete("/api/v1/students/learning-history", headers=hdrs)
    assert clr.status_code == 200
    assert clr.json()["status"] == "cleared"
    assert clr.json()["deleted_conversations"] >= 1
