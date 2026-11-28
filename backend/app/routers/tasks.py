"""
Study Tasks Router with Priority (Low, Medium, High, Critical) and Status Management
"""
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import StudyTask, Subject
from app.schemas.academic import StudyTaskCreate, StudyTaskUpdate, StudyTaskOut

router = APIRouter(prefix="/tasks", tags=["Study Task Management"])


def _format_task(task: StudyTask) -> dict:
    return {
        "id": task.id,
        "user_id": task.user_id,
        "subject_id": task.subject_id,
        "study_plan_id": task.study_plan_id,
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "status": task.status,
        "deadline": task.deadline,
        "estimated_minutes": task.estimated_minutes,
        "actual_minutes": task.actual_minutes,
        "completed_at": task.completed_at,
        "created_at": task.created_at,
        "subject_name": task.subject_rel.name if task.subject_rel else None,
        "subject_code": task.subject_rel.code if task.subject_rel else None
    }


@router.get("", response_model=List[StudyTaskOut])
def get_study_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    priority_filter: Optional[str] = Query(None, alias="priority"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List study tasks with optional filtering; seeds engineering tasks if empty."""
    query = db.query(StudyTask).filter(StudyTask.user_id == current_user.id)
    if status_filter:
        query = query.filter(StudyTask.status == status_filter)
    if priority_filter:
        query = query.filter(StudyTask.priority == priority_filter)

    tasks = query.order_by(StudyTask.created_at.desc()).all()
    return [_format_task(t) for t in tasks]


@router.get("/stats")
def get_task_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return real database study task statistics for the authenticated student."""
    tasks = db.query(StudyTask).filter(StudyTask.user_id == current_user.id).all()
    total = len(tasks)
    completed = [t for t in tasks if t.status == "Completed"]
    pending = [t for t in tasks if t.status != "Completed"]
    total_minutes = sum(int(t.estimated_minutes or 0) for t in tasks)
    completed_minutes = sum(int(t.estimated_minutes or 0) for t in completed)
    completion_pct = round((len(completed) / total) * 100.0, 1) if total > 0 else 0.0
    upcoming = [
        {"id": t.id, "title": t.title, "priority": t.priority, "deadline": t.deadline}
        for t in sorted([x for x in pending if x.deadline], key=lambda x: str(x.deadline))[:5]
    ]
    return {
        "total_tasks": total,
        "completed_tasks": len(completed),
        "pending_tasks": len(pending),
        "total_estimated_minutes": total_minutes,
        "completed_minutes": completed_minutes,
        "completion_percent": completion_pct,
        "upcoming_deadlines": upcoming,
    }


@router.post("", response_model=StudyTaskOut, status_code=status.HTTP_201_CREATED)
def create_study_task(
    data: StudyTaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new study task."""
    # Validate priority & status
    valid_priorities = ["Low", "Medium", "High", "Critical"]
    valid_statuses = ["Pending", "In Progress", "Completed", "Overdue"]

    priority = data.priority if data.priority in valid_priorities else "Medium"
    task_status = data.status if data.status in valid_statuses else "Pending"

    task = StudyTask(
        user_id=current_user.id,
        subject_id=data.subject_id,
        study_plan_id=data.study_plan_id,
        title=data.title.strip(),
        description=data.description,
        priority=priority,
        status=task_status,
        deadline=data.deadline,
        estimated_minutes=data.estimated_minutes
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _format_task(task)


@router.put("/{task_id}", response_model=StudyTaskOut)
def update_study_task(
    task_id: str,
    data: StudyTaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update task details with ownership check."""
    task = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found or access denied.")

    for field, val in data.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(task, field, val)

    if task.status == "Completed" and not task.completed_at:
        task.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(task)
    return _format_task(task)


@router.patch("/{task_id}/complete", response_model=StudyTaskOut)
def toggle_task_completion(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Toggle task status between Pending and Completed, rewarding XP on completion."""
    task = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found or access denied.")

    if task.status == "Completed":
        task.status = "Pending"
        task.completed_at = None
    else:
        task.status = "Completed"
        task.completed_at = datetime.now(timezone.utc)
        if current_user.profile:
            current_user.profile.xp_points = (current_user.profile.xp_points or 0) + 25

    db.commit()
    db.refresh(task)
    return _format_task(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete study task with ownership check."""
    task = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found or access denied.")

    db.delete(task)
    db.commit()
    return None
