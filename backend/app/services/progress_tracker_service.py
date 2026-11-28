"""
Learnify AI 2.0 - Phase 8: Smart Progress Tracker Service
Aggregates real learning activity, topic mastery, quiz performance, study time,
and cross-feature usage from SQLite/PostgreSQL. Never fabricates progress or statistics.
"""
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.academic import StudySession, StudyTask, Subject
from app.models.ai_learning import (
    AIConversation,
    Document,
    GeneratedNote,
    GeneratedQuestion,
    SolvedProblem,
)
from app.models.learning_brain import TopicPerformance
from app.models.quiz import QuizSession
from app.models.user import User
from app.services.ai.ai_manager import execute_chat_with_fallback


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_mastery_level(attempts: int, accuracy_rate: float) -> str:
    """
    Calculate meaningful mastery level from actual attempts and accuracy.
    Never marks a topic Mastered merely because a student opened it.
    """
    if attempts <= 0 or accuracy_rate < 40.0:
        return "Beginner"
    if accuracy_rate < 60.0 or attempts < 2:
        return "Developing"
    if accuracy_rate < 75.0:
        return "Intermediate"
    if accuracy_rate < 90.0 or attempts < 5:
        return "Advanced"
    return "Mastered"


def compute_revision_status(attempts: int, accuracy_rate: float, last_practiced: Optional[datetime]) -> str:
    if attempts <= 0 or accuracy_rate < 65.0:
        return "Needs Revision"
    if last_practiced:
        age_days = (datetime.now(timezone.utc) - last_practiced).days
        if age_days > 7:
            return "Needs Revision"
    if accuracy_rate < 80.0:
        return "Recommended"
    return "On Track"


def _compute_streak_days(active_dates: set[str]) -> int:
    if not active_dates:
        return 0
    today = datetime.now(timezone.utc).date()
    streak = 0
    cursor = today
    if cursor.isoformat() not in active_dates:
        cursor = today - timedelta(days=1)
    while cursor.isoformat() in active_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def build_smart_progress_snapshot(
    db: Session,
    user: User,
    days: int = 30,
    subject_filter: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute complete real-data Smart Progress Tracker metrics for the authenticated user."""
    now = datetime.now(timezone.utc)
    days_clamped = max(7, min(days, 365))
    cutoff = now - timedelta(days=days_clamped)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)

    subjects = db.query(Subject).filter(Subject.user_id == user.id).all()
    subject_by_id = {s.id: s for s in subjects}

    tasks = db.query(StudyTask).filter(StudyTask.user_id == user.id).all()
    sessions = db.query(StudySession).filter(StudySession.user_id == user.id).all()
    quizzes = db.query(QuizSession).filter(QuizSession.user_id == user.id).order_by(QuizSession.created_at.asc()).all()
    topic_perfs = db.query(TopicPerformance).filter(TopicPerformance.user_id == user.id).all()

    notes_count = db.query(GeneratedNote).filter(GeneratedNote.user_id == user.id).count()
    docs_count = db.query(Document).filter(Document.user_id == user.id).count()
    questions_count = db.query(GeneratedQuestion).filter(GeneratedQuestion.user_id == user.id).count()
    problems = db.query(SolvedProblem).filter(SolvedProblem.user_id == user.id).all()
    tutor_count = db.query(AIConversation).filter(AIConversation.user_id == user.id).count()

    subj_needle = (subject_filter or "").strip().lower()
    if subj_needle and subj_needle != "all":
        matched_sub_ids = {s.id for s in subjects if s.name.lower() == subj_needle}
        tasks = [t for t in tasks if (t.subject_id in matched_sub_ids)]
        sessions = [s for s in sessions if (s.subject_id in matched_sub_ids)]
        quizzes = [q for q in quizzes if (q.subject or "").lower() == subj_needle]
        topic_perfs = [
            tp for tp in topic_perfs
            if (tp.subject_id in matched_sub_ids)
        ]
        problems = [p for p in problems if (p.subject or "").lower() == subj_needle]

    # Study hours (filtered by date range for trends, plus weekly/monthly/total)
    total_minutes = sum(s.duration_minutes or 0 for s in sessions)
    weekly_minutes = sum(
        s.duration_minutes or 0
        for s in sessions
        if _as_utc(s.date) and _as_utc(s.date) >= week_ago
    )
    monthly_minutes = sum(
        s.duration_minutes or 0
        for s in sessions
        if _as_utc(s.date) and _as_utc(s.date) >= month_ago
    )

    # Active dates for streak & consistency
    active_dates: set[str] = set()
    active_dates_in_range: set[str] = set()
    for s in sessions:
        dt = _as_utc(s.date)
        if dt:
            active_dates.add(dt.date().isoformat())
            if dt >= cutoff:
                active_dates_in_range.add(dt.date().isoformat())
    for q in quizzes:
        dt = _as_utc(q.created_at)
        if dt:
            active_dates.add(dt.date().isoformat())
            if dt >= cutoff:
                active_dates_in_range.add(dt.date().isoformat())
    for p in problems:
        dt = _as_utc(p.created_at)
        if dt:
            active_dates.add(dt.date().isoformat())
            if dt >= cutoff:
                active_dates_in_range.add(dt.date().isoformat())
    for t in tasks:
        if t.status == "Completed":
            dt = _as_utc(t.updated_at or t.created_at)
            if dt:
                active_dates.add(dt.date().isoformat())
                if dt >= cutoff:
                    active_dates_in_range.add(dt.date().isoformat())

    streak_days = _compute_streak_days(active_dates)
    consistency_percent = round((len(active_dates_in_range) / days_clamped) * 100.0, 1)

    # Topic mastery list
    topic_mastery: List[Dict[str, Any]] = []
    seen_topics: set[str] = set()
    for tp in topic_perfs:
        last_dt = _as_utc(tp.last_practiced_at or tp.updated_at)
        if last_dt and last_dt < cutoff and tp.attempts > 0:
            pass  # Keep topic visible with its actual last_studied date
        mastery_lvl = compute_mastery_level(tp.attempts or 0, float(tp.accuracy_rate or 0.0))
        rev_status = compute_revision_status(tp.attempts or 0, float(tp.accuracy_rate or 0.0), last_dt)
        sub_obj = subject_by_id.get(tp.subject_id) if tp.subject_id else None
        completion_pct = round(min(100.0, (min(tp.attempts or 0, 5) / 5.0) * 40.0 + float(tp.accuracy_rate or 0.0) * 0.6), 1)
        topic_mastery.append({
            "topic_name": tp.topic_name,
            "subject_name": sub_obj.name if sub_obj else "General",
            "attempts": tp.attempts or 0,
            "quiz_accuracy": round(float(tp.accuracy_rate or 0.0), 1),
            "completion_percentage": completion_pct if (tp.attempts or 0) > 0 else 0.0,
            "mastery_level": mastery_lvl,
            "last_studied_at": last_dt.isoformat() if last_dt else None,
            "revision_status": rev_status,
        })
        seen_topics.add(tp.topic_name.lower())

    topic_mastery.sort(key=lambda x: (x["quiz_accuracy"], x["attempts"]))

    topics_completed = sum(1 for t in topic_mastery if t["mastery_level"] in {"Advanced", "Mastered"})
    total_topics = len(topic_mastery)
    topics_remaining = max(0, total_topics - topics_completed)

    # Quiz analytics
    quizzes_in_range = [
        q for q in quizzes
        if not _as_utc(q.created_at) or _as_utc(q.created_at) >= cutoff
    ]
    submitted_quizzes = [q for q in quizzes_in_range if q.status == "submitted"]
    avg_quiz_score = (
        round(sum(float(q.accuracy_percent or 0.0) for q in submitted_quizzes) / len(submitted_quizzes), 1)
        if submitted_quizzes
        else None
    )

    quiz_trend = [
        {
            "date": (_as_utc(q.submitted_at or q.created_at) or now).strftime("%Y-%m-%d"),
            "title": q.title,
            "subject": q.subject,
            "accuracy": round(float(q.accuracy_percent or 0.0), 1),
            "score": round(float(q.score or 0.0), 2),
            "total_marks": round(float(q.total_marks or 0.0), 2),
        }
        for q in submitted_quizzes[-20:]
    ]

    # Study trend by date (last 14 buckets or days_clamped up to 30 days)
    trend_days = min(days_clamped, 14)
    study_by_day: Dict[str, float] = {}
    for i in range(trend_days):
        d = (now - timedelta(days=(trend_days - 1 - i))).strftime("%Y-%m-%d")
        study_by_day[d] = 0.0
    for s in sessions:
        dt = _as_utc(s.date)
        if dt:
            key = dt.strftime("%Y-%m-%d")
            if key in study_by_day:
                study_by_day[key] = round(study_by_day[key] + (s.duration_minutes or 0) / 60.0, 2)

    study_trend = [
        {"date": d, "label": d[5:], "hours": hrs}
        for d, hrs in study_by_day.items()
    ]

    # Subject-wise progress
    subject_progress: List[Dict[str, Any]] = []
    for sub in subjects:
        if subj_needle and subj_needle != "all" and sub.name.lower() != subj_needle:
            continue
        sub_tasks = [t for t in tasks if t.subject_id == sub.id]
        sub_done = [t for t in sub_tasks if t.status == "Completed"]
        sub_sessions = [s for s in sessions if s.subject_id == sub.id]
        sub_quizzes = [q for q in submitted_quizzes if (q.subject or "").lower() == sub.name.lower()]
        sub_avg_acc = (
            round(sum(float(q.accuracy_percent or 0.0) for q in sub_quizzes) / len(sub_quizzes), 1)
            if sub_quizzes
            else None
        )
        subject_progress.append({
            "id": sub.id,
            "name": sub.name,
            "code": sub.code,
            "completion_percentage": round(float(sub.completion_percentage or 0.0), 1),
            "total_tasks": len(sub_tasks),
            "completed_tasks": len(sub_done),
            "study_hours": round(sum(s.duration_minutes or 0 for s in sub_sessions) / 60.0, 2),
            "quiz_count": len(sub_quizzes),
            "avg_quiz_accuracy": sub_avg_acc,
        })

    # Overall progress calculation from real records
    completed_tasks_count = sum(1 for t in tasks if t.status == "Completed")
    task_pct = (completed_tasks_count / len(tasks) * 100.0) if tasks else None
    subj_pct = (sum(float(s.completion_percentage or 0.0) for s in subjects) / len(subjects)) if subjects else None
    components = [v for v in [task_pct, subj_pct, avg_quiz_score] if v is not None]
    overall_progress = round(sum(components) / len(components), 1) if components else 0.0

    strong_topics = [t for t in topic_mastery if t["mastery_level"] in {"Advanced", "Mastered"}]
    weak_topics = [t for t in topic_mastery if t["revision_status"] == "Needs Revision"]

    return {
        "filters": {"days": days_clamped, "subject": subject_filter or "All"},
        "overview": {
            "overall_progress_percent": overall_progress,
            "has_progress_data": len(components) > 0,
            "total_topics_studied": total_topics,
            "topics_completed": topics_completed,
            "topics_remaining": topics_remaining,
            "total_study_hours": round(total_minutes / 60.0, 1),
            "weekly_study_hours": round(weekly_minutes / 60.0, 1),
            "monthly_study_hours": round(monthly_minutes / 60.0, 1),
            "quiz_attempts": len(quizzes_in_range),
            "completed_quizzes": len(submitted_quizzes),
            "average_quiz_score": avg_quiz_score,
            "study_streak_days": streak_days,
            "active_days_in_range": len(active_dates_in_range),
            "consistency_percent": consistency_percent,
            "completed_tasks": completed_tasks_count,
            "total_tasks": len(tasks),
        },
        "feature_activity": {
            "ai_tutor_sessions": tutor_count,
            "notes_created": notes_count,
            "documents_indexed": docs_count,
            "questions_generated": questions_count,
            "quizzes_completed": len(submitted_quizzes),
            "problems_solved": len(problems),
            "study_tasks_completed": completed_tasks_count,
        },
        "topic_mastery": topic_mastery,
        "subject_progress": subject_progress,
        "study_trend": study_trend,
        "quiz_trend": quiz_trend,
        "strong_topics": strong_topics[:6],
        "weak_topics": weak_topics[:6],
        "available_subjects": sorted({s.name for s in subjects} | {q.subject for q in quizzes if q.subject}),
    }


def generate_ai_progress_insights(snapshot: Dict[str, Any], education_level: str = "High School") -> Dict[str, Any]:
    """Generate real AI-powered insights grounded strictly in the student's actual snapshot metrics."""
    ov = snapshot["overview"]
    summary_payload = {
        "overall_progress_percent": ov["overall_progress_percent"],
        "total_topics_studied": ov["total_topics_studied"],
        "topics_completed": ov["topics_completed"],
        "total_study_hours": ov["total_study_hours"],
        "weekly_study_hours": ov["weekly_study_hours"],
        "quiz_attempts": ov["quiz_attempts"],
        "average_quiz_score": ov["average_quiz_score"],
        "study_streak_days": ov["study_streak_days"],
        "consistency_percent": ov["consistency_percent"],
        "weak_topics": snapshot["weak_topics"],
        "strong_topics": snapshot["strong_topics"],
        "subject_progress": snapshot["subject_progress"],
        "recent_quiz_trend": snapshot["quiz_trend"][-5:],
    }

    system_prompt = (
        f"You are Learnify AI Progress Coach advising a {education_level} student.\n"
        "Rules:\n"
        "- Base every observation strictly on the provided JSON metrics.\n"
        "- NEVER invent numbers, scores, or subjects not present in the JSON.\n"
        "- If data for a metric is 0 or null, acknowledge there is not enough recorded activity yet.\n"
        "- Return ONLY valid JSON with keys: "
        '"summary" (string), '
        '"improving_areas" (array of strings), '
        '"revision_priorities" (array of strings), '
        '"next_goals" (array of strings), '
        '"consistency_note" (string).'
    )

    res = execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": f"Student Progress Snapshot:\n{json.dumps(summary_payload)}"}],
    )
    if res.get("is_error"):
        return {"is_error": True, "error": res.get("content", "AI provider unavailable.")}

    raw = (res.get("content") or "").strip()
    try:
        start = raw.find("{")
        end = raw.rfind("}")
        parsed = json.loads(raw[start : end + 1]) if start != -1 and end != -1 else {}
        return {
            "is_error": False,
            "insights": {
                "summary": str(parsed.get("summary", raw[:400])),
                "improving_areas": parsed.get("improving_areas", []),
                "revision_priorities": parsed.get("revision_priorities", []),
                "next_goals": parsed.get("next_goals", []),
                "consistency_note": str(parsed.get("consistency_note", "")),
            },
        }
    except Exception:
        return {
            "is_error": False,
            "insights": {
                "summary": raw[:600],
                "improving_areas": [],
                "revision_priorities": [],
                "next_goals": [],
                "consistency_note": "",
            },
        }
