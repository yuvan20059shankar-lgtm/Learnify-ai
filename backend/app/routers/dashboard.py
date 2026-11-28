"""
Dashboard & Academic Overview Router
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.services.dashboard_service import get_student_dashboard_data

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("")
@router.get("/overview")
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve full dynamic student dashboard metrics."""
    return get_student_dashboard_data(db, current_user.id)


@router.get("/stats")
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve summary cards stats."""
    full_data = get_student_dashboard_data(db, current_user.id)
    return full_data["stats"]


@router.get("/profile")
def get_student_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Profile endpoint compatible with existing frontend API path."""
    full_data = get_student_dashboard_data(db, current_user.id)
    return full_data
