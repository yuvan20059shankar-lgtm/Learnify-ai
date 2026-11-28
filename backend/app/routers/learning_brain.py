"""
Learnify AI 2.0 - Phase 5: AI Learning Brain, Recommendations, Adaptive Learning, Revision, Paths & Study Buddy Routers
"""
import json
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import Subject, StudyTask
from app.models.learning_brain import (
    LearningProfile,
    LearningMetrics,
    TopicPerformance,
    WeaknessRecord,
    KnowledgeGap,
    Recommendation,
    RecommendationFeedback,
    LearningPath,
    LearningPathStep,
    RevisionSchedule,
    LearningInsight,
    StudyBuddyActivity,
    AdaptiveThresholdConfig
)
from app.schemas.learning_brain import (
    WeaknessRecordOut,
    KnowledgeGapOut,
    RecommendationOut,
    RecommendationFeedbackCreate,
    AdaptiveUpdateRequest,
    AdaptiveThresholdsUpdate,
    RevisionScheduleCreate,
    RevisionScheduleOut,
    LearningPathGenerateRequest,
    LearningPathOut,
    LearningInsightOut,
    StudyBuddyCheckInRequest
)
from app.services.learning_brain_service import (
    run_full_learning_brain_analysis,
    generate_hybrid_recommendations,
    compute_adaptive_next_steps,
    generate_learning_path,
    calculate_next_revision_date,
    collect_student_learning_data
)

brain_router = APIRouter(prefix="/learning-brain", tags=["AI Learning Brain"])
rec_router = APIRouter(prefix="/recommendations", tags=["Personalized Recommendations"])
adaptive_router = APIRouter(prefix="/adaptive-learning", tags=["Adaptive Learning Engine"])
revision_router = APIRouter(prefix="/revision", tags=["Smart Revision Engine"])
path_router = APIRouter(prefix="/learning-path", tags=["Personalized Learning Path"])
buddy_router = APIRouter(prefix="/study-buddy", tags=["AI Study Buddy"])


def _ensure_analyzed(db: Session, user_id: str) -> LearningProfile:
    lp = db.query(LearningProfile).filter(LearningProfile.user_id == user_id).first()
    if not lp:
        res = run_full_learning_brain_analysis(db, user_id)
        lp = res["learning_profile"]
    return lp


def _format_profile(lp: LearningProfile) -> dict:
    return {
        "id": lp.id,
        "user_id": lp.user_id,
        "strong_subjects": json.loads(lp.strong_subjects_json or "[]"),
        "weak_subjects": json.loads(lp.weak_subjects_json or "[]"),
        "strong_topics": json.loads(lp.strong_topics_json or "[]"),
        "weak_topics": json.loads(lp.weak_topics_json or "[]"),
        "consistency_score": lp.consistency_score,
        "concept_understanding_score": lp.concept_understanding_score,
        "revision_urgency_score": lp.revision_urgency_score,
        "improvement_trend": lp.improvement_trend,
        "measured_metrics": json.loads(lp.measured_metrics_json or "{}"),
        "estimated_characteristics": json.loads(lp.estimated_characteristics_json or "{}"),
        "last_analyzed_at": lp.last_analyzed_at
    }


# ==================== 1. AI LEARNING BRAIN ====================
@brain_router.get("/overview")
def get_learning_brain_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Central AI Learning Brain dashboard summary built from real DB records."""
    lp = _ensure_analyzed(db, current_user.id)
    weaknesses = db.query(WeaknessRecord).filter(WeaknessRecord.user_id == current_user.id, WeaknessRecord.is_resolved == False).all()
    gaps = db.query(KnowledgeGap).filter(KnowledgeGap.user_id == current_user.id, KnowledgeGap.status == "Open").all()
    recs = db.query(Recommendation).filter(Recommendation.user_id == current_user.id).order_by(Recommendation.ml_rank_score.desc()).limit(5).all()
    revisions = db.query(RevisionSchedule).filter(RevisionSchedule.user_id == current_user.id).order_by(RevisionSchedule.next_revision_at.asc()).limit(5).all()
    insights = db.query(LearningInsight).filter(LearningInsight.user_id == current_user.id).order_by(LearningInsight.created_at.desc()).all()
    metrics_history = db.query(LearningMetrics).filter(LearningMetrics.user_id == current_user.id).order_by(LearningMetrics.measured_at.asc()).limit(14).all()
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()

    return {
        "learning_dna": _format_profile(lp),
        "weaknesses_count": len(weaknesses),
        "knowledge_gaps_count": len(gaps),
        "recommendations": [
            {
                "id": r.id,
                "title": r.title,
                "subject_name": r.subject_name,
                "topic": r.topic,
                "priority": r.priority,
                "strategy_used": r.strategy_used,
                "ml_rank_score": r.ml_rank_score,
                "estimated_minutes": r.estimated_minutes,
                "is_completed": r.is_completed,
                "action_route": r.action_route
            } for r in recs
        ],
        "revision_priorities": [
            {
                "id": rev.id,
                "topic_name": rev.topic_name,
                "difficulty": rev.difficulty,
                "status": rev.status,
                "next_revision_at": rev.next_revision_at
            } for rev in revisions
        ],
        "insights": [
            {
                "id": ins.id,
                "category": ins.category,
                "insight_text": ins.insight_text,
                "supporting_data": json.loads(ins.supporting_data_json or "{}"),
                "is_positive": ins.is_positive,
                "created_at": ins.created_at
            } for ins in insights
        ],
        "subject_comparison": [
            {
                "name": s.name,
                "code": s.code,
                "completion": round(s.completion_percentage, 1),
                "difficulty": s.difficulty
            } for s in subjects
        ],
        "metrics_history": [
            {
                "period": m.period_label,
                "quiz_accuracy": m.quiz_accuracy,
                "study_minutes": m.study_duration_minutes,
                "completion_rate": m.topic_completion_rate
            } for m in metrics_history
        ]
    }


@brain_router.get("/profile")
def get_learning_dna_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve student's AI Learning DNA profile."""
    lp = _ensure_analyzed(db, current_user.id)
    return _format_profile(lp)


@brain_router.post("/analyze")
def trigger_learning_brain_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Re-run full AI Learning Brain analysis over current DB records."""
    res = run_full_learning_brain_analysis(db, current_user.id)
    return {
        "status": "analyzed",
        "learning_dna": _format_profile(res["learning_profile"]),
        "weaknesses_detected": res["weaknesses_count"],
        "knowledge_gaps_detected": res["gaps_count"]
    }


@brain_router.get("/weaknesses", response_model=List[WeaknessRecordOut])
def get_weaknesses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get detected academic weaknesses with severity levels."""
    _ensure_analyzed(db, current_user.id)
    return db.query(WeaknessRecord).filter(WeaknessRecord.user_id == current_user.id).order_by(WeaknessRecord.created_at.desc()).all()


@brain_router.get("/knowledge-gaps", response_model=List[KnowledgeGapOut])
def get_knowledge_gaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get prerequisite knowledge gaps and dependency chains."""
    _ensure_analyzed(db, current_user.id)
    gaps = db.query(KnowledgeGap).filter(KnowledgeGap.user_id == current_user.id).all()
    return [
        KnowledgeGapOut(
            id=g.id,
            subject_id=g.subject_id,
            target_topic=g.target_topic,
            missing_prerequisite=g.missing_prerequisite,
            prerequisite_chain=json.loads(g.prerequisite_chain_json or "[]"),
            severity=g.severity,
            status=g.status,
            explanation=g.explanation,
            created_at=g.created_at
        )
        for g in gaps
    ]


# ==================== 2. HYBRID RECOMMENDATIONS ====================
@rec_router.get("", response_model=List[RecommendationOut])
def list_recommendations(
    category: Optional[str] = None,
    saved_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List personalized recommendations across categories, excluding dismissed items."""
    from app.services.recommendation_ai_service import (
        ensure_recommendation_schema,
        generate_personalized_recommendations,
    )

    ensure_recommendation_schema(db)
    q = db.query(Recommendation).filter(
        Recommendation.user_id == current_user.id,
        Recommendation.is_dismissed.is_(False),
    )
    if category and category != "all":
        q = q.filter(Recommendation.category == category)
    if saved_only:
        q = q.filter(Recommendation.is_saved.is_(True))

    recs = q.order_by(Recommendation.is_completed.asc(), Recommendation.ml_rank_score.desc()).all()
    if not recs and not category and not saved_only:
        recs = generate_personalized_recommendations(db, current_user)
    return recs


@rec_router.post("/generate", response_model=List[RecommendationOut])
def regenerate_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Regenerate personalized recommendations using AI or transparent rule-based fallback."""
    from app.services.recommendation_ai_service import generate_personalized_recommendations

    return generate_personalized_recommendations(db, current_user)


@rec_router.post("/{rec_id}/save", response_model=RecommendationOut)
def toggle_save_recommendation(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bookmark/save or unsave a recommendation for later."""
    from app.services.recommendation_ai_service import ensure_recommendation_schema

    ensure_recommendation_schema(db)
    rec = db.query(Recommendation).filter(
        Recommendation.id == rec_id,
        Recommendation.user_id == current_user.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found or access denied.")
    rec.is_saved = not bool(rec.is_saved)
    db.commit()
    db.refresh(rec)
    return rec


@rec_router.post("/{rec_id}/dismiss", response_model=RecommendationOut)
def dismiss_recommendation(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Dismiss a recommendation so it is hidden and avoided in future generation."""
    from app.services.recommendation_ai_service import ensure_recommendation_schema

    ensure_recommendation_schema(db)
    rec = db.query(Recommendation).filter(
        Recommendation.id == rec_id,
        Recommendation.user_id == current_user.id,
    ).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found or access denied.")
    rec.is_dismissed = True
    db.commit()
    db.refresh(rec)
    return rec


@rec_router.post("/{rec_id}/complete", response_model=RecommendationOut)
def complete_recommendation(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark a recommendation as completed and award +15 XP."""
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id, Recommendation.user_id == current_user.id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found or access denied.")

    rec.is_completed = True
    rec.completed_at = datetime.now(timezone.utc)
    if current_user.profile:
        current_user.profile.xp_points = (current_user.profile.xp_points or 0) + 15
    db.commit()
    db.refresh(rec)
    return rec


@rec_router.post("/{rec_id}/feedback")
def submit_recommendation_feedback(
    rec_id: str,
    data: RecommendationFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Record student feedback on a recommendation to refine Ridge ranking weights."""
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id, Recommendation.user_id == current_user.id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found.")

    fb = RecommendationFeedback(
        recommendation_id=rec.id,
        user_id=current_user.id,
        rating=data.rating,
        helpful=data.helpful,
        comment=data.comment
    )
    db.add(fb)
    db.commit()
    return {"status": "feedback_recorded", "rating": data.rating}


# ==================== 3. ADAPTIVE LEARNING ENGINE ====================
@adaptive_router.get("/next-steps")
def get_adaptive_next_steps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Determine adaptive difficulty & next learning steps using multi-assessment scores."""
    return compute_adaptive_next_steps(db, current_user.id)


@adaptive_router.post("/update")
def update_topic_performance_and_adapt(
    data: AdaptiveUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Record topic quiz/practice performance and recalculate adaptive next steps."""
    tp = db.query(TopicPerformance).filter(
        TopicPerformance.user_id == current_user.id,
        TopicPerformance.topic_name == data.topic_name
    ).first()
    if not tp:
        tp = TopicPerformance(
            user_id=current_user.id,
            subject_id=data.subject_id,
            topic_name=data.topic_name,
            attempts=0,
            correct_answers=0
        )
        db.add(tp)

    tp.attempts += data.attempts
    tp.correct_answers += min(data.correct_answers, data.attempts)
    tp.accuracy_rate = round((tp.correct_answers / tp.attempts) * 100.0, 1) if tp.attempts > 0 else 0.0
    tp.confidence_level = data.confidence_level
    tp.difficulty = data.difficulty
    tp.mastery_status = "Mastered" if tp.accuracy_rate >= 80 else ("Proficient" if tp.accuracy_rate >= 60 else "Needs Foundation")
    tp.last_practiced_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(tp)

    next_steps = compute_adaptive_next_steps(db, current_user.id)
    return {
        "topic_performance": {
            "topic_name": tp.topic_name,
            "attempts": tp.attempts,
            "accuracy_rate": tp.accuracy_rate,
            "mastery_status": tp.mastery_status
        },
        "adaptive_plan": next_steps
    }


@adaptive_router.put("/thresholds")
def update_adaptive_thresholds(
    data: AdaptiveThresholdsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Admin endpoint to configure adaptive performance thresholds."""
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can configure thresholds.")

    config = db.query(AdaptiveThresholdConfig).first()
    if not config:
        config = AdaptiveThresholdConfig()
        db.add(config)

    config.beginner_max_score = data.beginner_max_score
    config.intermediate_max_score = data.intermediate_max_score
    config.min_assessments_for_confidence = data.min_assessments_for_confidence
    config.updated_by = current_user.id
    db.commit()
    db.refresh(config)
    return config


# ==================== 4. SMART REVISION ENGINE ====================
@revision_router.get("/schedule", response_model=List[RevisionScheduleOut])
def get_revision_schedule(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get spaced repetition revision schedule sorted by urgency."""
    _ensure_analyzed(db, current_user.id)
    return db.query(RevisionSchedule).filter(RevisionSchedule.user_id == current_user.id).order_by(RevisionSchedule.next_revision_at.asc()).all()


@revision_router.post("/schedule", response_model=RevisionScheduleOut)
def upsert_revision_schedule(
    data: RevisionScheduleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Log a revision session or override the spaced repetition schedule."""
    rev = db.query(RevisionSchedule).filter(
        RevisionSchedule.user_id == current_user.id,
        RevisionSchedule.topic_name == data.topic_name
    ).first()

    if not rev:
        rev = RevisionSchedule(
            user_id=current_user.id,
            subject_id=data.subject_id,
            topic_name=data.topic_name,
            repetition_count=0
        )
        db.add(rev)

    rev.difficulty = data.difficulty
    rev.last_performance_score = data.performance_score
    rev.repetition_count = (rev.repetition_count or 0) + 1
    rev.last_revised_at = datetime.now(timezone.utc)

    if data.override_next_revision_at:
        rev.next_revision_at = data.override_next_revision_at
        rev.is_overridden = True
        rev.status = "Scheduled"
    else:
        rev.next_revision_at = calculate_next_revision_date(data.performance_score, rev.repetition_count, data.difficulty)
        rev.is_overridden = False
        rev.status = "Scheduled"

    db.commit()
    db.refresh(rev)
    return rev


# ==================== 5. PERSONALIZED LEARNING PATH ====================
@path_router.get("", response_model=List[LearningPathOut])
def get_learning_paths(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve student's personalized learning paths."""
    paths = db.query(LearningPath).filter(LearningPath.user_id == current_user.id).order_by(LearningPath.created_at.desc()).all()
    if not paths:
        # Generate default path based on profile goal or first subject
        subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
        goal = f"Master {subjects[0].name}" if subjects else "Master Machine Learning"
        default_path = generate_learning_path(db, current_user.id, goal, subjects[0].id if subjects else None)
        paths = [default_path]
    return paths


@path_router.post("/generate", response_model=LearningPathOut, status_code=status.HTTP_201_CREATED)
def create_learning_path(
    data: LearningPathGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate a new dependency-aware personalized learning path."""
    return generate_learning_path(db, current_user.id, data.goal_title, data.subject_id)


@path_router.patch("/steps/{step_id}/complete")
def toggle_path_step_complete(
    step_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark a learning path milestone as Completed and advance the next step to Current."""
    step = db.query(LearningPathStep).join(LearningPath).filter(
        LearningPathStep.id == step_id,
        LearningPath.user_id == current_user.id
    ).first()
    if not step:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning path step not found.")

    step.status = "Completed"
    step.completed_at = datetime.now(timezone.utc)
    path = step.learning_path
    all_steps = sorted(path.steps, key=lambda s: s.step_order)
    completed = sum(1 for s in all_steps if s.status == "Completed")
    path.completion_percentage = round((completed / len(all_steps)) * 100.0, 1)

    for s in all_steps:
        if s.status == "Upcoming":
            s.status = "Current"
            break

    db.commit()
    return {"step_id": step.id, "status": step.status, "path_completion": path.completion_percentage}


# ==================== 6. AI STUDY BUDDY ====================
@buddy_router.get("/daily-goals")
def get_study_buddy_daily_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get today's Study Buddy goals, pending tasks, streak, and motivation."""
    data = collect_student_learning_data(db, current_user.id)
    today_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    activity = db.query(StudyBuddyActivity).filter(
        StudyBuddyActivity.user_id == current_user.id,
        StudyBuddyActivity.date_key == today_key
    ).first()

    goal_mins = int((data["profile"].preferred_study_hours if data["profile"] else 2.0) * 60)
    if not activity:
        activity = StudyBuddyActivity(
            user_id=current_user.id,
            date_key=today_key,
            daily_goal_minutes=goal_mins,
            completed_minutes=0,
            streak_at_checkin=data["profile"].learning_streak if data["profile"] else 0
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)

    pending_tasks = [t for t in data["tasks"] if t.status in ("Pending", "In Progress", "Overdue")]
    progress_pct = round(min(100.0, (activity.completed_minutes / max(1, activity.daily_goal_minutes)) * 100.0), 1)

    if progress_pct >= 100:
        motivation = "Outstanding consistency! You have reached 100% of your daily study goal."
    elif len(pending_tasks) > 0:
        motivation = f"You have {len(pending_tasks)} pending task(s). Completing '{pending_tasks[0].title}' next will build momentum."
    else:
        motivation = "Stay steady! Log a focused 30-minute sprint or complete a daily quiz to keep your streak alive."

    return {
        "date": today_key,
        "daily_goal_minutes": activity.daily_goal_minutes,
        "completed_minutes": activity.completed_minutes,
        "progress_percentage": progress_pct,
        "daily_quiz_completed": activity.daily_quiz_completed,
        "streak": data["profile"].learning_streak if data["profile"] else 0,
        "pending_tasks_count": len(pending_tasks),
        "top_pending_tasks": [{"id": t.id, "title": t.title, "priority": t.priority} for t in pending_tasks[:3]],
        "motivation_message": activity.motivation_message or motivation,
        "weekly_summary": {
            "study_minutes_7d": data["measured_metrics"]["recent_7d_study_minutes"],
            "active_days_7d": data["measured_metrics"]["active_days_last_7d"],
            "completed_tasks_total": data["measured_metrics"]["completed_tasks"]
        }
    }


@buddy_router.post("/check-in")
def study_buddy_check_in(
    data: StudyBuddyCheckInRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Record a daily Study Buddy check-in and update streak/XP."""
    today_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    activity = db.query(StudyBuddyActivity).filter(
        StudyBuddyActivity.user_id == current_user.id,
        StudyBuddyActivity.date_key == today_key
    ).first()

    if not activity:
        activity = StudyBuddyActivity(user_id=current_user.id, date_key=today_key)
        db.add(activity)

    activity.completed_minutes += data.completed_minutes
    if data.daily_goal_minutes:
        activity.daily_goal_minutes = data.daily_goal_minutes
    if data.daily_quiz_completed:
        activity.daily_quiz_completed = True
    if data.check_in_note:
        activity.check_in_note = data.check_in_note

    if current_user.profile:
        current_user.profile.xp_points = (current_user.profile.xp_points or 0) + 20
        activity.streak_at_checkin = current_user.profile.learning_streak or 1

    activity.motivation_message = f"Check-in recorded! +{data.completed_minutes}m logged today. Keep your academic momentum going."
    db.commit()
    db.refresh(activity)
    return {
        "status": "checked_in",
        "completed_minutes": activity.completed_minutes,
        "daily_goal_minutes": activity.daily_goal_minutes,
        "motivation_message": activity.motivation_message
    }


learning_brain_routers = [
    brain_router,
    rec_router,
    adaptive_router,
    revision_router,
    path_router,
    buddy_router
]
