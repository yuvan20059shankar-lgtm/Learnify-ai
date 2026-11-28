"""
Learnify AI 2.0 - Platform-Wide Student Feedback & Post-Launch Learning Experience Analytics
Covers all 10 core features with strict user isolation and privacy-conscious aggregation.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.academic import StudySession, StudyTask
from app.models.ai_learning import (
    AIConversation,
    AIMessageFeedback,
    AIUsageLog,
    Document,
    GeneratedNote,
    GeneratedQuestion,
    PlatformFeedback,
    SolvedProblem,
)
from app.models.learning_brain import Recommendation
from app.models.quiz import QuizSession
from app.models.user import User
from app.routers.auth import get_current_user, require_role

router = APIRouter(prefix="/feedback", tags=["Student Feedback & Quality Monitoring"])

CORE_FEATURES = {
    "ai_tutor",
    "personalized_learning",
    "study_planner",
    "notes_generator",
    "pdf_assistant",
    "question_generator",
    "problem_solver",
    "voice_image",
    "progress_tracker",
    "recommendations",
}

FEEDBACK_TYPES = {"helpful", "not_helpful", "incorrect", "suggestion", "technical_issue"}


class PlatformFeedbackCreate(BaseModel):
    feature_key: str
    rating: int = Field(default=5, ge=1, le=5)
    helpful: Optional[bool] = None
    feedback_type: str = "helpful"
    comment: Optional[str] = Field(default=None, max_length=2000)


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_platform_feedback(
    data: PlatformFeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit student rating, helpfulness, bug report, or suggestion for any of the 10 core features."""
    if data.feature_key not in CORE_FEATURES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid feature_key. Must be one of: {', '.join(sorted(CORE_FEATURES))}",
        )
    fb_type = data.feedback_type if data.feedback_type in FEEDBACK_TYPES else "helpful"
    row = PlatformFeedback(
        user_id=current_user.id,
        feature_key=data.feature_key,
        rating=data.rating,
        helpful=data.helpful,
        feedback_type=fb_type,
        comment=(data.comment or "").strip() or None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "feature_key": row.feature_key,
        "rating": row.rating,
        "helpful": row.helpful,
        "feedback_type": row.feedback_type,
        "comment": row.comment,
        "created_at": row.created_at,
    }


@router.get("/mine")
def list_my_feedback(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return only the authenticated student's own submitted feedback."""
    rows = (
        db.query(PlatformFeedback)
        .filter(PlatformFeedback.user_id == current_user.id)
        .order_by(PlatformFeedback.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "feature_key": r.feature_key,
            "rating": r.rating,
            "helpful": r.helpful,
            "feedback_type": r.feedback_type,
            "comment": r.comment,
            "is_reviewed": r.is_reviewed,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/admin/analytics")
def get_post_launch_analytics(
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """
    Admin-only privacy-conscious Learning Experience Analytics & Feedback Summary.
    Aggregates DAU/MAU, feature usage, engagement, and feedback without exposing private conversations or PII.
    """
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    month_ago = now - timedelta(days=30)

    total_users = db.query(func.count(User.id)).scalar() or 0
    dau_ids = {
        r[0] for r in db.query(AIUsageLog.user_id).filter(AIUsageLog.created_at >= day_ago).distinct().all()
    } | {
        r[0] for r in db.query(QuizSession.user_id).filter(QuizSession.created_at >= day_ago).distinct().all()
    } | {
        r[0] for r in db.query(StudyTask.user_id).filter(StudyTask.updated_at >= day_ago).distinct().all()
    }

    mau_ids = {
        r[0] for r in db.query(AIUsageLog.user_id).filter(AIUsageLog.created_at >= month_ago).distinct().all()
    } | {
        r[0] for r in db.query(QuizSession.user_id).filter(QuizSession.created_at >= month_ago).distinct().all()
    } | {
        r[0] for r in db.query(StudyTask.user_id).filter(StudyTask.updated_at >= month_ago).distinct().all()
    }

    total_tasks = db.query(func.count(StudyTask.id)).scalar() or 0
    done_tasks = db.query(func.count(StudyTask.id)).filter(StudyTask.status == "Completed").scalar() or 0
    total_recs = db.query(func.count(Recommendation.id)).scalar() or 0
    done_recs = db.query(func.count(Recommendation.id)).filter(Recommendation.is_completed.is_(True)).scalar() or 0

    feature_usage = {
        "ai_tutor_conversations": db.query(func.count(AIConversation.id)).scalar() or 0,
        "study_sessions": db.query(func.count(StudySession.id)).scalar() or 0,
        "study_tasks_total": total_tasks,
        "study_tasks_completed": done_tasks,
        "notes_generated": db.query(func.count(GeneratedNote.id)).scalar() or 0,
        "documents_uploaded": db.query(func.count(Document.id)).scalar() or 0,
        "questions_generated": db.query(func.count(GeneratedQuestion.id)).scalar() or 0,
        "quizzes_submitted": db.query(func.count(QuizSession.id)).filter(QuizSession.status == "submitted").scalar() or 0,
        "problems_solved": db.query(func.count(SolvedProblem.id)).scalar() or 0,
        "recommendations_total": total_recs,
        "recommendations_completed": done_recs,
    }

    fb_by_feature = (
        db.query(
            PlatformFeedback.feature_key,
            func.count(PlatformFeedback.id),
            func.avg(PlatformFeedback.rating),
        )
        .group_by(PlatformFeedback.feature_key)
        .all()
    )
    fb_by_type = dict(
        db.query(PlatformFeedback.feedback_type, func.count(PlatformFeedback.id))
        .group_by(PlatformFeedback.feedback_type)
        .all()
    )
    tutor_fb_by_type = dict(
        db.query(AIMessageFeedback.feedback_type, func.count(AIMessageFeedback.id))
        .group_by(AIMessageFeedback.feedback_type)
        .all()
    )

    return {
        "users": {
            "total_registered": total_users,
            "daily_active_users": len(dau_ids),
            "monthly_active_users": len(mau_ids),
        },
        "feature_usage": feature_usage,
        "feedback_summary": {
            "by_feature": [
                {"feature_key": fk, "count": cnt, "avg_rating": round(float(avg or 0.0), 2)}
                for fk, cnt, avg in fb_by_feature
            ],
            "by_type": fb_by_type,
            "ai_tutor_message_feedback": tutor_fb_by_type,
        },
    }


@router.get("/admin/backups")
def get_backup_status(
    _: User = Depends(require_role("admin")),
):
    """Admin-only: Return non-secret backup status history (never exposes credentials or file downloads)."""
    import json
    import os
    from app.services.backup_service import DEFAULT_BACKUP_ROOT

    status_file = os.path.join(DEFAULT_BACKUP_ROOT, "backup_status.json")
    if not os.path.exists(status_file):
        return {"backups": []}
    with open(status_file, "r", encoding="utf-8") as f:
        return {"backups": json.load(f)}
