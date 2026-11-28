"""
Notifications Router: Alerts, Reminders, and Mark As Read
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import Notification
from app.schemas.academic import NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationOut])
def get_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List notifications for student; auto-seeds initial welcome & alert if empty."""
    notifs = db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).all()

    if not notifs:
        initial = [
            {
                "title": "Welcome to Learnify AI 2.0",
                "message": "Your academic workspace has been configured for Semester 4 curriculum.",
                "notification_type": "system",
                "is_read": False,
                "link_url": "/dashboard"
            },
            {
                "title": "Exam Alert: CSE2503 Algorithms",
                "message": "Midterm test 1 scheduled in 6 days. Start an adaptive revision sprint.",
                "notification_type": "exam_alert",
                "is_read": False,
                "link_url": "/dashboard/exam-prep"
            },
            {
                "title": "Daily Study Goal Active",
                "message": "Target: 4 hours of focused study today to maintain your 5-day streak.",
                "notification_type": "study_reminder",
                "is_read": False,
                "link_url": "/dashboard/pomodoro"
            }
        ]
        for n in initial:
            new_n = Notification(user_id=current_user.id, **n)
            db.add(new_n)
        db.commit()
        notifs = db.query(Notification).filter(Notification.user_id == current_user.id).all()

    return notifs


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark notification as read with ownership check."""
    notif = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")

    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif
