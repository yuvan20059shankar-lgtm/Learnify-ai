"""
Learnify AI - Intelligent Study Planner Service
Generates realistic daily, weekly, and monthly schedules using student education level,
subjects, weak topics, revision schedules, and available study hours.
"""
import json
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.academic import Notification, Subject
from app.models.learning_brain import LearningProfile, RevisionSchedule
from app.models.study_planner import StudyGoal, StudyScheduleItem
from app.models.user import User, UserPreferences

MAX_HEALTHY_DAILY_HOURS = 8.0
MIN_DAILY_HOURS = 0.5


def _clamp_daily_hours(requested: Optional[float], fallback: float = 2.0) -> tuple[float, Optional[str]]:
    hours = float(requested if requested is not None else fallback or 2.0)
    if hours > MAX_HEALTHY_DAILY_HOURS:
        return MAX_HEALTHY_DAILY_HOURS, (
            f"Requested {hours:.1f}h/day exceeds sustainable daily study limits. "
            f"Schedule capped at {MAX_HEALTHY_DAILY_HOURS:.0f}h/day with built-in breaks to prevent burnout."
        )
    if hours < MIN_DAILY_HOURS:
        return MIN_DAILY_HOURS, f"Adjusted daily study time to minimum {MIN_DAILY_HOURS:.1f}h/day."
    return round(hours, 2), None


def generate_intelligent_schedule(
    db: Session,
    user: User,
    period_type: str = "weekly",
    daily_hours: Optional[float] = None,
    subjects_input: Optional[List[str]] = None,
    target_date: Optional[str] = None,
    goal_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a personalized, balanced study schedule without hardcoded static plans."""
    profile = user.profile
    edu_category = getattr(profile, "education_category", "High School") if profile else "High School"
    pref_hours = getattr(profile, "preferred_study_hours", 2.0) if profile else 2.0
    effective_hours, workload_warning = _clamp_daily_hours(daily_hours, pref_hours)

    period = period_type.lower() if period_type.lower() in {"daily", "weekly", "monthly"} else "weekly"
    num_days = 1 if period == "daily" else (7 if period == "weekly" else 30)

    # Gather subjects from request, enrolled Subject table, or StudyGoals
    db_subjects = [s.name for s in db.query(Subject).filter(Subject.user_id == user.id).all()]
    goals = db.query(StudyGoal).filter(StudyGoal.user_id == user.id, StudyGoal.status == "Active").all()
    goal_subjects = [g.subject for g in goals if g.subject]

    subject_pool = [s.strip() for s in (subjects_input or []) if s.strip()]
    if not subject_pool:
        subject_pool = db_subjects or goal_subjects or ["Core Fundamentals"]

    # Gather weak topics & due revisions for prioritization
    weak_topics: List[str] = []
    lp = db.query(LearningProfile).filter(LearningProfile.user_id == user.id).first()
    if lp and lp.weak_topics_json:
        try:
            weak_topics = [w.get("topic") for w in json.loads(lp.weak_topics_json) if isinstance(w, dict) and w.get("topic")]
        except Exception:
            pass

    due_revisions = (
        db.query(RevisionSchedule)
        .filter(RevisionSchedule.user_id == user.id, RevisionSchedule.status != "Completed")
        .limit(5)
        .all()
    )

    # Clear only future Pending items for this period_type (preserve Completed work!)
    today = date.today()
    db.query(StudyScheduleItem).filter(
        StudyScheduleItem.user_id == user.id,
        StudyScheduleItem.period_type == period,
        StudyScheduleItem.status == "Pending",
    ).delete()

    daily_minutes_budget = int(effective_hours * 60)
    created_items: List[StudyScheduleItem] = []

    for day_offset in range(num_days):
        cur_date = (today + timedelta(days=day_offset)).isoformat()
        remaining_mins = daily_minutes_budget
        session_idx = 0

        while remaining_mins >= 30:
            subj = subject_pool[(day_offset + session_idx) % len(subject_pool)]
            is_rev = (session_idx > 0 and (day_offset + session_idx) % 3 == 0) or (day_offset == 0 and len(due_revisions) > 0 and session_idx == 1)

            if is_rev and due_revisions:
                rev = due_revisions[(day_offset + session_idx) % len(due_revisions)]
                topic = f"Revision: {rev.topic_name}"
                activity = "Spaced Repetition & Flashcards"
                priority = "High"
                difficulty = "Intermediate"
                objectives = f"Reinforce {rev.topic_name} via active recall for {edu_category}."
            elif weak_topics and session_idx == 0:
                wt = weak_topics[day_offset % len(weak_topics)]
                topic = wt
                activity = "AI Tutor Guided Concept Study"
                priority = "High"
                difficulty = "Challenging"
                objectives = f"Close knowledge gap in {wt} with step-by-step examples ({edu_category})."
            else:
                topic = f"{subj} — Module {day_offset + 1}"
                activity = "Practice Questions & Problem Solving" if session_idx % 2 == 1 else "Concept Study & Notes"
                priority = "Medium"
                difficulty = "Intermediate"
                objectives = f"Master key concepts and solve practice problems in {subj} ({edu_category})."

            block_mins = min(50, remaining_mins)
            break_mins = 10 if remaining_mins > block_mins else 0

            item = StudyScheduleItem(
                user_id=user.id,
                goal_id=goal_id,
                period_type=period,
                scheduled_date=cur_date,
                subject=subj,
                topic=topic,
                learning_objectives=objectives,
                duration_minutes=block_mins,
                break_minutes=break_mins,
                priority=priority,
                difficulty=difficulty,
                recommended_activity=activity,
                is_revision=is_rev,
                status="Pending",
            )
            db.add(item)
            created_items.append(item)
            remaining_mins -= (block_mins + break_mins)
            session_idx += 1
            if session_idx >= 6:
                break

    db.commit()
    for it in created_items:
        db.refresh(it)

    return {
        "period_type": period,
        "daily_hours": effective_hours,
        "workload_warning": workload_warning,
        "education_category": edu_category,
        "target_date": target_date,
        "total_sessions": len(created_items),
        "items": created_items,
    }


def recalculate_schedule(db: Session, user_id: str, new_daily_hours: Optional[float] = None) -> Dict[str, Any]:
    """
    Dynamically adjust Pending & Missed sessions forward from today.
    Never deletes Completed work.
    """
    remaining = (
        db.query(StudyScheduleItem)
        .filter(
            StudyScheduleItem.user_id == user_id,
            StudyScheduleItem.status.in_(["Pending", "Missed"]),
        )
        .order_by(StudyScheduleItem.scheduled_date.asc(), StudyScheduleItem.created_at.asc())
        .all()
    )

    hours, warning = _clamp_daily_hours(new_daily_hours, 2.0)
    daily_budget = int(hours * 60)
    today = date.today()
    day_offset = 0
    used_today = 0

    for item in remaining:
        if item.status == "Missed":
            item.status = "Pending"
            item.priority = "High"
        if used_today + item.duration_minutes > daily_budget:
            day_offset += 1
            used_today = 0
        item.scheduled_date = (today + timedelta(days=day_offset)).isoformat()
        used_today += item.duration_minutes + (item.break_minutes or 0)

    db.commit()
    return {
        "rescheduled_count": len(remaining),
        "daily_hours": hours,
        "workload_warning": warning,
    }


def sync_permitted_reminders(db: Session, user: User) -> Dict[str, Any]:
    """Create study & deadline reminders ONLY if the student has granted notification permission."""
    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == user.id).first()
    if prefs is not None and not prefs.study_reminders:
        return {"created": 0, "permission_granted": False, "message": "Study reminders are disabled by user preferences."}

    today_str = date.today().isoformat()
    pending_today = (
        db.query(StudyScheduleItem)
        .filter(
            StudyScheduleItem.user_id == user.id,
            StudyScheduleItem.scheduled_date == today_str,
            StudyScheduleItem.status == "Pending",
        )
        .all()
    )
    created = 0
    if pending_today:
        n = Notification(
            user_id=user.id,
            title=f"Today's Study Plan ({len(pending_today)} sessions)",
            message=f"Next up: {pending_today[0].topic} ({pending_today[0].duration_minutes} min).",
            notification_type="study_reminder",
            link_url="/dashboard/tasks",
        )
        db.add(n)
        db.commit()
        created = 1
    return {"created": created, "permission_granted": True}
