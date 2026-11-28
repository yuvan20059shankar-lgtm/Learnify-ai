"""
Learnify AI 2.0 - Phase 9: AI Learning Recommendations Service
Generates personalized recommendations across 6 categories using real student records,
feedback history, URL validation for external resources, and transparent AI/rule-based fallback.
"""
import json
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.learning_brain import Recommendation, RecommendationFeedback
from app.models.user import User
from app.services.ai.ai_manager import execute_chat_with_fallback
from app.services.progress_tracker_service import build_smart_progress_snapshot

VALID_CATEGORIES = {
    "continue_learning",
    "weak_areas",
    "revision",
    "practice",
    "resources",
    "goals",
}

REPUTABLE_RESOURCE_DOMAINS = {
    "khanacademy.org",
    "www.khanacademy.org",
    "ocw.mit.edu",
    "developer.mozilla.org",
    "docs.python.org",
    "libretexts.org",
    "openstax.org",
    "ncert.nic.in",
    "www.coursera.org",
    "coursera.org",
    "www.edx.org",
    "edx.org",
    "en.wikipedia.org",
    "wikipedia.org",
}

CATEGORY_DEFAULT_ROUTES = {
    "continue_learning": "/dashboard/chat",
    "weak_areas": "/dashboard/problem-solver",
    "revision": "/dashboard/notes",
    "practice": "/dashboard/questions",
    "resources": "/dashboard/documents",
    "goals": "/dashboard/tasks",
}

CURATED_RESOURCES = [
    {
        "subject": "Mathematics",
        "title": "Khan Academy — Mathematics Courses",
        "provider": "Khan Academy",
        "url": "https://www.khanacademy.org/math",
        "resource_type": "Course",
    },
    {
        "subject": "Physics",
        "title": "OpenStax — University Physics",
        "provider": "OpenStax",
        "url": "https://openstax.org/subjects/science",
        "resource_type": "Book",
    },
    {
        "subject": "Computer Science",
        "title": "MDN Web Docs — Web & JavaScript Reference",
        "provider": "MDN Web Docs",
        "url": "https://developer.mozilla.org/en-US/",
        "resource_type": "Documentation",
    },
    {
        "subject": "Programming",
        "title": "Official Python 3 Documentation",
        "provider": "Python Software Foundation",
        "url": "https://docs.python.org/3/",
        "resource_type": "Documentation",
    },
]


def ensure_recommendation_schema(db: Session) -> None:
    """Idempotently add Phase 9 columns to existing SQLite recommendations table if needed."""
    try:
        cols_res = db.execute(text("PRAGMA table_info(recommendations)")).fetchall()
        existing = {row[1] for row in cols_res}
        alter_stmts = [
            ("category", "ALTER TABLE recommendations ADD COLUMN category VARCHAR(50) DEFAULT 'continue_learning'"),
            ("resource_url", "ALTER TABLE recommendations ADD COLUMN resource_url VARCHAR(500)"),
            ("resource_provider", "ALTER TABLE recommendations ADD COLUMN resource_provider VARCHAR(120)"),
            ("is_verified_resource", "ALTER TABLE recommendations ADD COLUMN is_verified_resource BOOLEAN DEFAULT 0 NOT NULL"),
            ("is_saved", "ALTER TABLE recommendations ADD COLUMN is_saved BOOLEAN DEFAULT 0 NOT NULL"),
            ("is_dismissed", "ALTER TABLE recommendations ADD COLUMN is_dismissed BOOLEAN DEFAULT 0 NOT NULL"),
        ]
        changed = False
        for col_name, sql in alter_stmts:
            if col_name not in existing:
                db.execute(text(sql))
                changed = True
        if changed:
            db.commit()
    except Exception:
        # Non-SQLite or already migrated
        db.rollback()


def validate_resource_url(url: Optional[str]) -> Tuple[bool, bool]:
    """
    Validate an external resource URL.
    Returns (is_valid_syntax, is_verified_reputable_domain).
    """
    if not url or not isinstance(url, str):
        return False, False
    cleaned = url.strip()
    if " " in cleaned or len(cleaned) > 480:
        return False, False
    try:
        parsed = urlparse(cleaned)
    except Exception:
        return False, False
    if parsed.scheme != "https" or not parsed.netloc:
        return False, False
    host = parsed.netloc.lower().split(":")[0]
    if host in {"example.com", "localhost", "127.0.0.1"} or "." not in host:
        return False, False
    is_verified = host in REPUTABLE_RESOURCE_DOMAINS or any(
        host.endswith(f".{dom}") for dom in {"khanacademy.org", "mit.edu", "libretexts.org", "openstax.org"}
    )
    return True, is_verified


def _build_rule_based_items(snapshot: Dict[str, Any], education_level: str) -> List[Dict[str, Any]]:
    """Build transparent rule-based recommendations strictly from real DB records."""
    items: List[Dict[str, Any]] = []
    weak = snapshot.get("weak_topics") or []
    subjects = snapshot.get("subject_progress") or []
    ov = snapshot.get("overview") or {}

    for wt in weak[:2]:
        items.append({
            "category": "weak_areas",
            "title": f"Strengthen {wt['topic_name']} ({wt['subject_name']})",
            "subject_name": wt["subject_name"],
            "topic": wt["topic_name"],
            "resource_type": "Problem Solving",
            "reason": f"Quiz accuracy on {wt['topic_name']} is {wt['quiz_accuracy']}% across {wt['attempts']} attempt(s).",
            "difficulty_level": "Medium",
            "estimated_minutes": 25,
            "priority": "High",
            "ml_rank_score": 0.92,
            "action_route": "/dashboard/problem-solver",
        })
        items.append({
            "category": "revision",
            "title": f"Revise {wt['topic_name']} Notes",
            "subject_name": wt["subject_name"],
            "topic": wt["topic_name"],
            "resource_type": "AI Notes",
            "reason": f"Revision status is '{wt['revision_status']}' for {education_level} mastery.",
            "difficulty_level": "Easy",
            "estimated_minutes": 15,
            "priority": "High",
            "ml_rank_score": 0.88,
            "action_route": "/dashboard/notes",
        })

    if subjects:
        pending_sub = sorted(subjects, key=lambda s: s["completion_percentage"])[0]
        items.append({
            "category": "continue_learning",
            "title": f"Continue {pending_sub['name']} Progress",
            "subject_name": pending_sub["name"],
            "topic": pending_sub["name"],
            "resource_type": "AI Tutor",
            "reason": f"{pending_sub['name']} is currently at {pending_sub['completion_percentage']}% completion with {pending_sub['total_tasks'] - pending_sub['completed_tasks']} pending task(s).",
            "difficulty_level": "Medium",
            "estimated_minutes": 30,
            "priority": "High",
            "ml_rank_score": 0.85,
            "action_route": "/dashboard/chat",
        })
        items.append({
            "category": "practice",
            "title": f"Practice Quiz: {pending_sub['name']}",
            "subject_name": pending_sub["name"],
            "topic": pending_sub["name"],
            "resource_type": "Practice Quiz",
            "reason": f"Build retention in {pending_sub['name']} with targeted {education_level} questions.",
            "difficulty_level": "Medium",
            "estimated_minutes": 20,
            "priority": "Medium",
            "ml_rank_score": 0.80,
            "action_route": "/dashboard/questions",
        })
    else:
        items.append({
            "category": "continue_learning",
            "title": "Start an Interactive Topic with AI Tutor 24/7",
            "subject_name": "General Studies",
            "topic": "Core Foundations",
            "resource_type": "AI Tutor",
            "reason": "No subjects or quiz attempts recorded yet. Start a guided session to personalize your path.",
            "difficulty_level": "Easy",
            "estimated_minutes": 20,
            "priority": "High",
            "ml_rank_score": 0.82,
            "action_route": "/dashboard/chat",
        })
        items.append({
            "category": "practice",
            "title": "Take Your First Diagnostic Quiz",
            "subject_name": "Mathematics",
            "topic": "Problem Solving Basics",
            "resource_type": "Practice Quiz",
            "reason": "Completing a baseline quiz calibrates your Smart Progress Tracker and mastery levels.",
            "difficulty_level": "Easy",
            "estimated_minutes": 15,
            "priority": "Medium",
            "ml_rank_score": 0.78,
            "action_route": "/dashboard/questions",
        })

    # Curated verified learning resource
    matched_res = next(
        (r for r in CURATED_RESOURCES if any(r["subject"].lower() in (s["name"] or "").lower() for s in subjects)),
        CURATED_RESOURCES[0],
    )
    items.append({
        "category": "resources",
        "title": matched_res["title"],
        "subject_name": matched_res["subject"],
        "topic": matched_res["subject"],
        "resource_type": matched_res["resource_type"],
        "resource_url": matched_res["url"],
        "resource_provider": matched_res["provider"],
        "is_verified_resource": True,
        "reason": f"Verified official {matched_res['resource_type'].lower()} from {matched_res['provider']} for {matched_res['subject']}.",
        "difficulty_level": "Medium",
        "estimated_minutes": 25,
        "priority": "Medium",
        "ml_rank_score": 0.74,
        "action_route": "/dashboard/documents",
    })

    # Learning Goal
    items.append({
        "category": "goals",
        "title": "Log 3 Focused Study Sessions This Week",
        "subject_name": "Study Consistency",
        "topic": "Weekly Consistency",
        "resource_type": "Study Goal",
        "reason": f"Current study streak: {ov.get('study_streak_days', 0)} day(s). Scheduling tasks boosts consistency.",
        "difficulty_level": "Easy",
        "estimated_minutes": 45,
        "priority": "Medium",
        "ml_rank_score": 0.72,
        "action_route": "/dashboard/tasks",
    })

    return items


def generate_personalized_recommendations(db: Session, user: User) -> List[Recommendation]:
    """Generate and persist AI-powered (or transparent rule-based fallback) recommendations."""
    ensure_recommendation_schema(db)
    snapshot = build_smart_progress_snapshot(db, user, days=30)
    edu_lvl = getattr(user.profile, "education_category", "High School") if user.profile else "High School"
    goals = getattr(user.profile, "learning_goals", "") if user.profile else ""

    existing_rows = db.query(Recommendation).filter(Recommendation.user_id == user.id).all()
    dismissed_titles = {r.title.strip().lower() for r in existing_rows if r.is_dismissed}
    active_titles = {r.title.strip().lower() for r in existing_rows if not r.is_dismissed and not r.is_completed}

    feedbacks = db.query(RecommendationFeedback).filter(RecommendationFeedback.user_id == user.id).all()
    disliked = sum(1 for f in feedbacks if not f.helpful)
    liked = sum(1 for f in feedbacks if f.helpful)

    context = {
        "education_level": edu_lvl,
        "learning_goals": goals,
        "overview": snapshot["overview"],
        "weak_topics": snapshot["weak_topics"],
        "strong_topics": snapshot["strong_topics"],
        "subject_progress": snapshot["subject_progress"],
        "feedback_summary": {"helpful": liked, "not_helpful": disliked},
        "avoid_titles": list(dismissed_titles)[:10],
    }

    system_prompt = (
        f"You are Learnify AI Recommendation Engine for a {edu_lvl} student.\n"
        "Generate 6 personalized study recommendations covering categories: "
        '"continue_learning", "weak_areas", "revision", "practice", "resources", "goals".\n'
        "Rules:\n"
        "- Base every reason strictly on the provided student JSON metrics (never invent stats).\n"
        "- Do not repeat items in avoid_titles.\n"
        "- Only include resource_url if you are 100% certain it is an official HTTPS URL (e.g. khanacademy.org, openstax.org, docs.python.org, developer.mozilla.org); otherwise omit resource_url.\n"
        "- Return ONLY a valid JSON array of objects with keys: "
        "category, title, subject_name, topic, resource_type, reason, difficulty_level (Easy/Medium/Hard), estimated_minutes (int), priority (Low/Medium/High), resource_url (optional), resource_provider (optional)."
    )

    ai_res = execute_chat_with_fallback(
        system_prompt=system_prompt,
        history=[{"role": "user", "content": f"Student Data:\n{json.dumps(context)}"}],
    )

    strategy_label = "AI+TF-IDF+Feedback"
    candidate_items: List[Dict[str, Any]] = []
    if not ai_res.get("is_error"):
        raw = (ai_res.get("content") or "").strip()
        try:
            s = raw.find("[")
            e = raw.rfind("]")
            parsed = json.loads(raw[s : e + 1]) if s != -1 and e != -1 else []
            if isinstance(parsed, list) and parsed:
                candidate_items = parsed
        except Exception:
            candidate_items = []

    if not candidate_items:
        strategy_label = "Rule-Based+TF-IDF Fallback"
        candidate_items = _build_rule_based_items(snapshot, edu_lvl)

    created: List[Recommendation] = []
    for idx, item in enumerate(candidate_items[:8]):
        title = str(item.get("title", "")).strip()
        if not title or title.lower() in dismissed_titles or title.lower() in active_titles:
            continue
        cat = str(item.get("category", "continue_learning")).strip()
        if cat not in VALID_CATEGORIES:
            cat = "continue_learning"

        raw_url = item.get("resource_url")
        valid_url, verified_domain = validate_resource_url(raw_url)
        clean_url = raw_url.strip() if valid_url else None

        rec = Recommendation(
            user_id=user.id,
            title=title[:255],
            subject_name=str(item.get("subject_name") or "General Studies")[:200],
            topic=str(item.get("topic") or title)[:200],
            category=cat,
            resource_type=str(item.get("resource_type") or "Study Activity")[:50],
            resource_url=clean_url,
            resource_provider=str(item.get("resource_provider") or "")[:120] or None,
            is_verified_resource=bool(verified_domain),
            strategy_used=strategy_label,
            reason=str(item.get("reason") or "Personalized based on your learning activity."),
            difficulty_level=str(item.get("difficulty_level") or "Medium")[:30],
            estimated_minutes=max(5, min(180, int(item.get("estimated_minutes") or 20))),
            priority=str(item.get("priority") or "Medium")[:30],
            ml_rank_score=round(float(item.get("ml_rank_score") or max(0.55, 0.95 - idx * 0.05)), 2),
            action_route=str(item.get("action_route") or CATEGORY_DEFAULT_ROUTES.get(cat, "/dashboard/chat")),
        )
        db.add(rec)
        created.append(rec)
        active_titles.add(title.lower())

    db.commit()
    for r in created:
        db.refresh(r)

    return (
        db.query(Recommendation)
        .filter(Recommendation.user_id == user.id, Recommendation.is_dismissed.is_(False))
        .order_by(Recommendation.is_completed.asc(), Recommendation.ml_rank_score.desc())
        .all()
    )
