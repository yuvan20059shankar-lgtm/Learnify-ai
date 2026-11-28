"""
Analytics & Smart Progress Tracker Endpoints:
Dashboard Analytics, Study Hours History, Subject Progress, Topic Mastery, and AI Insights.
"""
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.academic import StudySession, StudyTask, Subject
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.academic import (
    AnalyticsDashboardOut,
    StudyHoursDataPoint,
    SubjectProgressItem,
)
from app.services.progress_tracker_service import (
    _as_utc,
    build_smart_progress_snapshot,
    generate_ai_progress_insights,
)

router = APIRouter(prefix="/analytics", tags=["Learning Analytics & Smart Progress Tracker"])


class SmartProgressInsightsRequest(BaseModel):
    days: int = 30
    subject: Optional[str] = None


@router.get("/dashboard", response_model=AnalyticsDashboardOut)
def get_analytics_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate high-level analytics from actual database records."""
    sessions = db.query(StudySession).filter(StudySession.user_id == current_user.id).all()
    tasks = db.query(StudyTask).filter(StudyTask.user_id == current_user.id).all()
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()

    total_minutes = sum(s.duration_minutes or 0 for s in sessions)
    total_hours = round(total_minutes / 60.0, 1)

    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    weekly_minutes = sum(
        s.duration_minutes or 0 for s in sessions if _as_utc(s.date) and _as_utc(s.date) >= week_ago
    )
    monthly_minutes = sum(
        s.duration_minutes or 0 for s in sessions if _as_utc(s.date) and _as_utc(s.date) >= month_ago
    )

    completed_tasks = [t for t in tasks if t.status == "Completed"]
    pending_tasks = [t for t in tasks if t.status != "Completed"]

    profile = current_user.profile
    streak = profile.learning_streak if profile else 0
    xp = profile.xp_points if profile else 0
    completion_pct = round((len(completed_tasks) / len(tasks)) * 100.0, 1) if tasks else 0.0

    return {
        "total_study_hours": total_hours,
        "weekly_study_hours": round(weekly_minutes / 60.0, 1),
        "monthly_study_hours": round(monthly_minutes / 60.0, 1),
        "completed_tasks_count": len(completed_tasks),
        "pending_tasks_count": len(pending_tasks),
        "total_subjects_count": len(subjects),
        "average_attendance": completion_pct,
        "study_streak_days": streak,
        "learning_xp": xp,
    }


@router.get("/study-hours", response_model=List[StudyHoursDataPoint])
def get_study_hours_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Daily study hours data points over the last 7 days from actual StudySession records."""
    now = datetime.now(timezone.utc)
    target = float(current_user.profile.preferred_study_hours) if current_user.profile else 2.0
    sessions = db.query(StudySession).filter(StudySession.user_id == current_user.id).all()

    hours_by_date = {}
    for s in sessions:
        dt = _as_utc(s.date)
        if dt:
            key = dt.strftime("%Y-%m-%d")
            hours_by_date[key] = hours_by_date.get(key, 0.0) + (s.duration_minutes or 0) / 60.0

    result = []
    for i in range(7):
        day_dt = now - timedelta(days=(6 - i))
        d_str = day_dt.strftime("%Y-%m-%d")
        hrs = round(hours_by_date.get(d_str, 0.0), 2)
        eff = round(min(100.0, (hrs / max(0.5, target)) * 100.0), 1) if hrs > 0 else 0.0
        result.append({
            "date": d_str,
            "day": day_dt.strftime("%a"),
            "hours": hrs,
            "target": target,
            "efficiency_score": eff,
        })
    return result


@router.get("/subject-progress", response_model=List[SubjectProgressItem])
def get_subject_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Subject progress metrics based on completion and study tasks."""
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    results = []
    for sub in subjects:
        sub_tasks = db.query(StudyTask).filter(StudyTask.subject_id == sub.id).all()
        completed = [t for t in sub_tasks if t.status == "Completed"]
        results.append({
            "id": sub.id,
            "name": sub.name,
            "code": sub.code,
            "completion_percentage": sub.completion_percentage,
            "total_tasks": len(sub_tasks),
            "completed_tasks": len(completed),
            "difficulty": sub.difficulty,
            "color": sub.color,
        })
    return results


@router.get("/smart-progress")
def get_smart_progress(
    days: int = Query(30, ge=7, le=365),
    subject: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Complete Smart Progress Tracker payload: overview, topic mastery, subject progress, trends, and feature activity."""
    return build_smart_progress_snapshot(db, current_user, days=days, subject_filter=subject)


@router.post("/smart-progress/insights")
def get_smart_progress_ai_insights(
    data: SmartProgressInsightsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate AI-powered progress insights strictly from the student's actual DB records."""
    days = max(7, min(data.days, 365))
    snapshot = build_smart_progress_snapshot(db, current_user, days=days, subject_filter=data.subject)
    edu_lvl = getattr(current_user.profile, "education_category", "High School") if current_user.profile else "High School"
    res = generate_ai_progress_insights(snapshot, education_level=edu_lvl)
    if res.get("is_error"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=res.get("error", "AI provider unavailable."),
        )
    return {"insights": res["insights"], "generated_at": datetime.now(timezone.utc).isoformat()}
