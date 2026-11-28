"""
Study Plan Router with Adaptive Sprint Planning & CRUD
"""
from typing import List, Optional
import json
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import StudyPlan
from app.models.study_planner import StudyGoal, StudyScheduleItem
from app.schemas.academic import StudyPlanCreate, StudyPlanUpdate, StudyPlanOut
from app.services.study_planner_service import (
    generate_intelligent_schedule,
    recalculate_schedule,
    sync_permitted_reminders,
)

router = APIRouter(prefix="/study-plans", tags=["Study Plans"])


@router.get("", response_model=List[StudyPlanOut])
def get_study_plans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List study plans for student."""
    plans = db.query(StudyPlan).filter(StudyPlan.user_id == current_user.id).order_by(StudyPlan.created_at.desc()).all()
    if not plans:
        # Create initial default adaptive sprint
        default_plan = StudyPlan(
            user_id=current_user.id,
            title="Core Algorithms & Networks Mastery Sprint",
            description="Adaptive sprint focusing on graph theory, DP recurrences and subnet routing.",
            target_subject="Design & Analysis of Algorithms",
            total_hours=14.0,
            status="Active"
        )
        db.add(default_plan)
        db.commit()
        db.refresh(default_plan)
        plans = [default_plan]
    return plans


@router.post("", response_model=StudyPlanOut, status_code=status.HTTP_201_CREATED)
def create_study_plan(
    data: StudyPlanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new adaptive study plan."""
    plan = StudyPlan(
        user_id=current_user.id,
        title=data.title.strip(),
        description=data.description,
        target_subject=data.target_subject,
        total_hours=data.total_hours or 10.0,
        start_date=data.start_date,
        end_date=data.end_date,
        status=data.status or "Active"
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.put("/{plan_id}", response_model=StudyPlanOut)
def update_study_plan(
    plan_id: str,
    data: StudyPlanUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update existing study plan with ownership verification."""
    plan = db.query(StudyPlan).filter(StudyPlan.id == plan_id, StudyPlan.user_id == current_user.id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study plan not found or access denied.")

    for field, val in data.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(plan, field, val)

    db.commit()
    db.refresh(plan)
    return plan


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a study plan."""
    plan = db.query(StudyPlan).filter(StudyPlan.id == plan_id, StudyPlan.user_id == current_user.id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study plan not found or access denied.")

    db.delete(plan)
    db.commit()
    return None


# ==================== INTELLIGENT AI STUDY PLANNER ====================
class StudyGoalCreate(BaseModel):
    title: str
    subject: str = "General Studies"
    topics: List[str] = []
    target_date: Optional[str] = None
    daily_hours: float = 2.0
    priority: str = "Medium"


class ScheduleGenerateRequest(BaseModel):
    period_type: str = "weekly"  # daily, weekly, monthly
    daily_hours: Optional[float] = None
    subjects: List[str] = []
    target_date: Optional[str] = None
    goal_id: Optional[str] = None


class ScheduleItemStatusUpdate(BaseModel):
    status: Optional[str] = None  # Pending, Completed, Missed
    scheduled_date: Optional[str] = None  # YYYY-MM-DD for drag-and-drop rescheduling


class RecalculateRequest(BaseModel):
    daily_hours: Optional[float] = None


def _serialize_item(it: StudyScheduleItem) -> dict:
    return {
        "id": it.id,
        "goal_id": it.goal_id,
        "period_type": it.period_type,
        "scheduled_date": it.scheduled_date,
        "subject": it.subject,
        "topic": it.topic,
        "learning_objectives": it.learning_objectives,
        "duration_minutes": it.duration_minutes,
        "break_minutes": it.break_minutes,
        "priority": it.priority,
        "difficulty": it.difficulty,
        "recommended_activity": it.recommended_activity,
        "is_revision": bool(it.is_revision),
        "status": it.status,
    }


@router.get("/goals")
def list_study_goals(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goals = db.query(StudyGoal).filter(StudyGoal.user_id == current_user.id).order_by(StudyGoal.created_at.desc()).all()
    return [
        {
            "id": g.id,
            "title": g.title,
            "subject": g.subject,
            "topics": json.loads(g.topics_json or "[]"),
            "target_date": g.target_date,
            "daily_hours": g.daily_hours,
            "priority": g.priority,
            "status": g.status,
            "progress_percent": g.progress_percent,
        }
        for g in goals
    ]


@router.post("/goals", status_code=status.HTTP_201_CREATED)
def create_study_goal(data: StudyGoalCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goal = StudyGoal(
        user_id=current_user.id,
        title=data.title.strip(),
        subject=data.subject.strip(),
        topics_json=json.dumps(data.topics),
        target_date=data.target_date,
        daily_hours=max(0.5, min(8.0, float(data.daily_hours or 2.0))),
        priority=data.priority,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {
        "id": goal.id,
        "title": goal.title,
        "subject": goal.subject,
        "topics": data.topics,
        "target_date": goal.target_date,
        "daily_hours": goal.daily_hours,
        "priority": goal.priority,
        "status": goal.status,
        "progress_percent": goal.progress_percent,
    }


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_goal(
    goal_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = db.query(StudyGoal).filter(StudyGoal.id == goal_id, StudyGoal.user_id == current_user.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Study goal not found.")
    db.delete(goal)
    db.commit()
    return None


@router.get("/stats")
def get_study_planner_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real database schedule & study time statistics."""
    from datetime import date
    today_str = date.today().isoformat()
    items = db.query(StudyScheduleItem).filter(StudyScheduleItem.user_id == current_user.id).all()
    total = len(items)
    completed = [it for it in items if it.status == "Completed"]
    pending = [it for it in items if it.status == "Pending"]
    missed = [it for it in items if it.status == "Missed"]
    today_items = [it for it in items if it.scheduled_date == today_str]
    today_completed = sum(1 for it in today_items if it.status == "Completed")
    return {
        "total_sessions": total,
        "completed_sessions": len(completed),
        "pending_sessions": len(pending),
        "missed_sessions": len(missed),
        "total_study_minutes": sum(int(it.duration_minutes or 0) for it in completed),
        "planned_study_minutes": sum(int(it.duration_minutes or 0) for it in items),
        "today_total": len(today_items),
        "today_completed": today_completed,
        "today_completion_percent": round((today_completed / len(today_items)) * 100.0, 1) if today_items else 0.0,
        "overall_completion_percent": round((len(completed) / total) * 100.0, 1) if total > 0 else 0.0,
    }


@router.post("/generate")
def generate_study_plan_schedule(
    data: ScheduleGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate personalized daily, weekly, or monthly study schedule."""
    res = generate_intelligent_schedule(
        db=db,
        user=current_user,
        period_type=data.period_type,
        daily_hours=data.daily_hours,
        subjects_input=data.subjects,
        target_date=data.target_date,
        goal_id=data.goal_id,
    )
    return {
        **{k: v for k, v in res.items() if k != "items"},
        "items": [_serialize_item(it) for it in res["items"]],
    }


@router.get("/schedule")
def get_study_schedule(
    period_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(StudyScheduleItem).filter(StudyScheduleItem.user_id == current_user.id)
    if period_type:
        q = q.filter(StudyScheduleItem.period_type == period_type.lower())
    items = q.order_by(StudyScheduleItem.scheduled_date.asc(), StudyScheduleItem.created_at.asc()).all()
    return {"items": [_serialize_item(it) for it in items]}


@router.patch("/schedule/{item_id}")
def update_schedule_item_status(
    item_id: str,
    data: ScheduleItemStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(StudyScheduleItem).filter(
        StudyScheduleItem.id == item_id,
        StudyScheduleItem.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="Schedule item not found.")
    if data.status is not None:
        if data.status not in {"Pending", "Completed", "Missed"}:
            raise HTTPException(status_code=400, detail="Status must be Pending, Completed, or Missed.")
        item.status = data.status
    if data.scheduled_date is not None:
        item.scheduled_date = data.scheduled_date.strip()
    db.commit()
    db.refresh(item)
    return _serialize_item(item)


@router.post("/recalculate")
def recalculate_study_schedule(
    data: RecalculateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Recalculate remaining Pending/Missed sessions without deleting Completed work."""
    return recalculate_schedule(db, current_user.id, new_daily_hours=data.daily_hours)


@router.post("/reminders/sync")
def sync_study_reminders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Send study reminders only if student has enabled study_reminders permission."""
    return sync_permitted_reminders(db, current_user)
