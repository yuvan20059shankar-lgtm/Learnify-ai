"""
Pydantic Schemas for Subjects, Study Plans, Tasks, Analytics & Notifications
"""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


# ---------------- Subjects ----------------
class SubjectCreate(BaseModel):
    name: str = Field(..., examples=["Machine Learning Techniques"])
    code: str = Field(..., examples=["CSE3012"])
    credits: int = Field(default=4, ge=1, le=10)
    semester: int = Field(default=4, ge=1, le=8)
    difficulty: str = Field(default="Intermediate", examples=["Intermediate"])
    completion_percentage: Optional[float] = Field(default=0.0, ge=0.0, le=100.0)
    examination_date: Optional[datetime] = None
    color: Optional[str] = "#6366f1"
    description: Optional[str] = None


class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    credits: Optional[int] = None
    semester: Optional[int] = None
    difficulty: Optional[str] = None
    completion_percentage: Optional[float] = None
    examination_date: Optional[datetime] = None
    color: Optional[str] = None
    description: Optional[str] = None


class SubjectOut(BaseModel):
    id: str
    user_id: str
    name: str
    code: str
    credits: int
    semester: int
    difficulty: str
    completion_percentage: float
    examination_date: Optional[datetime] = None
    color: str
    description: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------- Study Plans ----------------
class StudyPlanCreate(BaseModel):
    title: str = Field(..., examples=["Semester 4 Midterm Revision Sprint"])
    description: Optional[str] = None
    target_subject: Optional[str] = None
    total_hours: Optional[float] = 12.0
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    status: Optional[str] = "Active"


class StudyPlanUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    target_subject: Optional[str] = None
    total_hours: Optional[float] = None
    end_date: Optional[datetime] = None
    status: Optional[str] = None


class StudyPlanOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    target_subject: Optional[str] = None
    total_hours: float
    status: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------- Study Tasks ----------------
class StudyTaskCreate(BaseModel):
    title: str = Field(..., examples=["Implement Bellman-Ford Shortest Path Algorithm"])
    description: Optional[str] = None
    subject_id: Optional[str] = None
    study_plan_id: Optional[str] = None
    priority: str = Field(default="Medium", examples=["High"])  # Low, Medium, High, Critical
    status: str = Field(default="Pending", examples=["Pending"])  # Pending, In Progress, Completed, Overdue
    deadline: Optional[datetime] = None
    estimated_minutes: int = Field(default=45, ge=5, le=600)


class StudyTaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    subject_id: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    deadline: Optional[datetime] = None
    estimated_minutes: Optional[int] = None
    actual_minutes: Optional[int] = None


class StudyTaskOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    study_plan_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    priority: str
    status: str
    deadline: Optional[datetime] = None
    estimated_minutes: int
    actual_minutes: int
    completed_at: Optional[datetime] = None
    created_at: datetime
    subject_name: Optional[str] = None
    subject_code: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------- Notifications ----------------
class NotificationOut(BaseModel):
    id: str
    user_id: str
    title: str
    message: str
    notification_type: str
    is_read: bool
    link_url: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------- Analytics ----------------
class AnalyticsDashboardOut(BaseModel):
    total_study_hours: float
    weekly_study_hours: float
    monthly_study_hours: float
    completed_tasks_count: int
    pending_tasks_count: int
    total_subjects_count: int
    average_attendance: float
    study_streak_days: int
    learning_xp: int


class StudyHoursDataPoint(BaseModel):
    date: str
    day: str
    hours: float
    target: float
    efficiency_score: int


class SubjectProgressItem(BaseModel):
    id: str
    name: str
    code: str
    completion_percentage: float
    total_tasks: int
    completed_tasks: int
    difficulty: str
    color: str
