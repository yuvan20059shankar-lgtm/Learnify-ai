"""
Pydantic Schemas for Universal Student Profile, Preferences & Credentials
"""
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class StudentProfileOut(BaseModel):
    id: str
    user_id: str
    full_name: str
    first_name: str
    last_name: str
    student_id: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    education_category: str = "High School"
    grade_or_class: Optional[str] = None
    board: Optional[str] = None
    medium: Optional[str] = None
    exam_name: Optional[str] = None
    target_exam_date: Optional[str] = None
    preparation_level: Optional[str] = "Intermediate"
    skill_goals: List[str] = []
    is_minor: bool = False
    uses_cgpa: bool = False
    university: str = ""
    college: Optional[str] = ""
    degree: str = ""
    branch: str = "General Studies"
    semester: int = 1
    academic_year: str = "2025-2026"
    year: int = 1
    current_cgpa: float = 0.0
    target_cgpa: float = 0.0
    learning_goals: List[str] = []
    preferred_study_hours: float = 2.0
    preferred_learning_style: str = "Visual & Practical"
    weak_subjects: List[str] = []
    strong_subjects: List[str] = []
    learning_streak: int = 1
    xp_points: int = 100
    avatar_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    student_id: Optional[str] = None
    phone_number: Optional[str] = None
    education_category: Optional[str] = None
    grade_or_class: Optional[str] = None
    board: Optional[str] = None
    medium: Optional[str] = None
    exam_name: Optional[str] = None
    target_exam_date: Optional[str] = None
    preparation_level: Optional[str] = None
    skill_goals: Optional[List[str]] = None
    is_minor: Optional[bool] = None
    uses_cgpa: Optional[bool] = None
    university: Optional[str] = None
    college: Optional[str] = None
    degree: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[int] = None
    academic_year: Optional[str] = None
    year: Optional[int] = None
    current_cgpa: Optional[float] = None
    target_cgpa: Optional[float] = None
    learning_goals: Optional[List[str]] = None
    weak_subjects: Optional[List[str]] = None
    strong_subjects: Optional[List[str]] = None
    preferred_study_hours: Optional[float] = None
    preferred_learning_style: Optional[str] = None
    avatar_url: Optional[str] = None


class UserPreferencesOut(BaseModel):
    theme: str
    email_notifications: bool
    study_reminders: bool
    sound_effects: bool
    weekly_digest: bool
    pomodoro_work_minutes: str
    pomodoro_break_minutes: str

    model_config = ConfigDict(from_attributes=True)


class UserPreferencesUpdate(BaseModel):
    theme: Optional[str] = None
    email_notifications: Optional[bool] = None
    study_reminders: Optional[bool] = None
    sound_effects: Optional[bool] = None
    weekly_digest: Optional[bool] = None
    pomodoro_work_minutes: Optional[str] = None
    pomodoro_break_minutes: Optional[str] = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str
