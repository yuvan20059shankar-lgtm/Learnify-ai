"""
Organized Canonical v1 API Endpoints:
/api/v1/users, /api/v1/profile, /api/v1/chat, /api/v1/planner,
/api/v1/quizzes, /api/v1/progress, /api/v1/recommendations, /api/v1/ai/providers/settings
All endpoints enforce JWT authentication, ownership checks, RBAC, and pagination.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.models.student_profile import StudentProfile
from app.models.ai_learning import AIConversation
from app.models.study_planner import StudyGoal
from app.models.quiz import QuizSession
from app.models.learning_brain import LearningMetrics, TopicPerformance, Recommendation
from app.models.ai_provider_setting import AIProviderSetting
from app.repositories.base import BaseRepository
from app.core.security import validate_password_strength
from app.routers.auth import get_current_user, require_role
from app.routers.students import (
    get_student_profile as _get_student_profile,
    update_student_profile as _update_student_profile,
    change_password as _change_student_password,
)
from app.schemas.student import PasswordChangeRequest, StudentProfileOut, StudentProfileUpdate
from app.services.auth_service import revoke_user_sessions

users_router = APIRouter(prefix="/users", tags=["Users"])
profile_router = APIRouter(prefix="/profile", tags=["Profile"])
chat_v1_router = APIRouter(prefix="/chat", tags=["Chat"])
planner_v1_router = APIRouter(prefix="/planner", tags=["Planner"])
quizzes_v1_router = APIRouter(prefix="/quizzes", tags=["Quizzes"])
progress_v1_router = APIRouter(prefix="/progress", tags=["Progress"])
recommendations_v1_router = APIRouter(prefix="/recommendations", tags=["Recommendations"])
ai_settings_router = APIRouter(prefix="/ai", tags=["Universal AI Tutor"])

_user_repo = BaseRepository(User)
_conv_repo = BaseRepository(AIConversation)
_goal_repo = BaseRepository(StudyGoal)
_quiz_repo = BaseRepository(QuizSession)
_rec_repo = BaseRepository(Recommendation)
_provider_repo = BaseRepository(AIProviderSetting)


class AIProviderSettingUpdate(BaseModel):
    default_model: Optional[str] = Field(default=None, min_length=1, max_length=120)
    priority: Optional[int] = Field(default=None, ge=1, le=99)
    is_enabled: Optional[bool] = None
    base_url: Optional[str] = Field(default=None, max_length=255)


@users_router.get("")
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Admin-only paginated user directory."""
    items, total = _user_repo.list_paginated(db, skip=skip, limit=limit, order_by=User.created_at.desc())
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [
            {"id": u.id, "email": u.email, "role": u.role, "is_active": u.is_active, "created_at": u.created_at}
            for u in items
        ],
    }


@users_router.get("/me")
def get_my_user(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
        "is_active": current_user.is_active,
        "created_at": current_user.created_at,
    }


@users_router.get("/profile", response_model=StudentProfileOut)
def get_user_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Retrieve the authenticated user's profile."""
    return _get_student_profile(current_user=current_user, db=db)


@users_router.put("/profile", response_model=StudentProfileOut)
def update_user_profile(
    data: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile, education level, language, and learning goals."""
    return _update_student_profile(data=data, current_user=current_user, db=db)


@users_router.put("/change-password")
def change_user_password(
    data: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change password with strong password enforcement and revoke existing refresh sessions."""
    try:
        validate_password_strength(data.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    result = _change_student_password(data=data, current_user=current_user, db=db)
    revoke_user_sessions(db, current_user.id)
    return result


@profile_router.get("")
def get_student_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prof = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found.")
    return {
        "id": prof.id,
        "user_id": prof.user_id,
        "first_name": prof.first_name,
        "last_name": prof.last_name,
        "education_category": prof.education_category,
        "grade_or_class": prof.grade_or_class,
        "preparation_level": prof.preparation_level,
        "university": prof.university,
        "branch": prof.branch,
        "semester": prof.semester,
        "xp_points": prof.xp_points,
        "learning_streak": prof.learning_streak,
    }


@chat_v1_router.get("/conversations")
def list_chat_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Paginated conversations owned by the authenticated user."""
    items, total = _conv_repo.list_paginated(
        db, user_id=current_user.id, skip=skip, limit=limit, order_by=AIConversation.updated_at.desc()
    )
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [
            {"id": c.id, "title": c.title, "mode": c.mode, "is_saved": c.is_saved, "updated_at": c.updated_at}
            for c in items
        ],
    }


@planner_v1_router.get("/goals")
def list_planner_goals(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Paginated study goals owned by the authenticated user."""
    items, total = _goal_repo.list_paginated(
        db, user_id=current_user.id, skip=skip, limit=limit, order_by=StudyGoal.created_at.desc()
    )
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [
            {
                "id": g.id,
                "title": g.title,
                "subject": g.subject,
                "priority": g.priority,
                "status": g.status,
                "progress_percent": g.progress_percent,
                "target_date": g.target_date,
            }
            for g in items
        ],
    }


@quizzes_v1_router.get("/attempts")
def list_quiz_attempts(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Paginated quiz attempts owned by the authenticated user."""
    items, total = _quiz_repo.list_paginated(
        db, user_id=current_user.id, skip=skip, limit=limit, order_by=QuizSession.created_at.desc()
    )
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [
            {
                "id": q.id,
                "title": q.title,
                "subject": q.subject,
                "topic": q.topic,
                "score": q.score,
                "accuracy_percent": q.accuracy_percent,
                "status": q.status,
                "created_at": q.created_at,
            }
            for q in items
        ],
    }


@progress_v1_router.get("")
def get_learning_progress(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return learning progress metrics and topic performance records for the user."""
    metrics = db.query(LearningMetrics).filter(LearningMetrics.user_id == current_user.id).first()
    topics = (
        db.query(TopicPerformance)
        .filter(TopicPerformance.user_id == current_user.id)
        .order_by(TopicPerformance.updated_at.desc())
        .limit(50)
        .all()
    )
    return {
        "user_id": current_user.id,
        "metrics": {
            "quiz_accuracy": float(metrics.quiz_accuracy or 0.0) if metrics else 0.0,
            "study_duration_minutes": int(metrics.study_duration_minutes or 0) if metrics else 0,
            "topic_completion_rate": float(metrics.topic_completion_rate or 0.0) if metrics else 0.0,
            "session_count": int(metrics.session_count or 0) if metrics else 0,
        },
        "topics": [
            {
                "id": t.id,
                "topic": t.topic_name,
                "accuracy_rate": t.accuracy_rate,
                "confidence_level": t.confidence_level,
                "mastery_status": t.mastery_status,
            }
            for t in topics
        ],
    }


@recommendations_v1_router.get("")
def list_recommendations(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Paginated personalized recommendations owned by the authenticated user."""
    items, total = _rec_repo.list_paginated(
        db, user_id=current_user.id, skip=skip, limit=limit, order_by=Recommendation.created_at.desc()
    )
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [
            {"id": r.id, "title": r.title, "category": r.category, "priority": r.priority, "status": r.status}
            for r in items
        ],
    }


@ai_settings_router.get("/providers/settings")
def list_ai_provider_settings(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List non-secret AI provider metadata stored in ai_provider_settings."""
    items, total = _provider_repo.list_paginated(db, skip=0, limit=50, order_by=AIProviderSetting.priority.asc())
    return {
        "total": total,
        "items": [
            {
                "id": p.id,
                "provider_id": p.provider_id,
                "display_name": p.display_name,
                "default_model": p.default_model,
                "priority": p.priority,
                "is_enabled": p.is_enabled,
                "supports_vision": p.supports_vision,
                "is_local": p.is_local,
                "base_url": p.base_url,
            }
            for p in items
        ],
    }


@ai_settings_router.put("/providers/settings/{provider_id}")
def update_ai_provider_setting(
    provider_id: str,
    data: AIProviderSettingUpdate,
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Admin-only update of non-secret AI provider metadata."""
    setting = db.query(AIProviderSetting).filter(AIProviderSetting.provider_id == provider_id.lower()).first()
    if not setting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI provider setting not found.")
    updated = _provider_repo.update(db, setting, data.model_dump(exclude_unset=True))
    return {
        "provider_id": updated.provider_id,
        "display_name": updated.display_name,
        "default_model": updated.default_model,
        "priority": updated.priority,
        "is_enabled": updated.is_enabled,
        "base_url": updated.base_url,
    }


v1_foundation_routers = [
    users_router,
    profile_router,
    chat_v1_router,
    planner_v1_router,
    quizzes_v1_router,
    progress_v1_router,
    recommendations_v1_router,
    ai_settings_router,
]
