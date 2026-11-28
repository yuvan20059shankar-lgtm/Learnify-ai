"""
Universal Student Profile Model
Supports all 10 education categories from Primary School to Independent Learning.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from app.core.database import Base

EDUCATION_CATEGORIES = [
    "Primary School",
    "Middle School",
    "High School",
    "Higher Secondary",
    "Diploma",
    "Undergraduate",
    "Postgraduate",
    "Competitive Examination Preparation",
    "Professional Certification",
    "Independent Learning",
]

CGPA_CATEGORIES = {"Diploma", "Undergraduate", "Postgraduate"}


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    full_name = Column(String(200), default="Learner", nullable=False)
    first_name = Column(String(100), default="Learner", nullable=False)
    last_name = Column(String(100), default="Student", nullable=False)
    student_id = Column(String(50), nullable=True, index=True)
    phone_number = Column(String(50), nullable=True)

    # Universal Education Category & Level-Specific Details
    education_category = Column(String(60), default="High School", nullable=False)
    grade_or_class = Column(String(60), nullable=True)       # School: Class / Grade
    board = Column(String(100), nullable=True)               # School: CBSE, ICSE, IB, State Board
    medium = Column(String(60), nullable=True)               # School: English, Hindi, etc.
    exam_name = Column(String(150), nullable=True)           # Competitive: JEE, NEET, SAT, UPSC, etc.
    target_exam_date = Column(String(50), nullable=True)     # Competitive: YYYY-MM-DD
    preparation_level = Column(String(60), default="Intermediate")  # Very Easy / Beginner / Intermediate / Advanced / Expert
    skill_goals = Column(Text, default='[]')                 # Independent / Professional: JSON list
    is_minor = Column(Boolean, default=False, nullable=False)
    uses_cgpa = Column(Boolean, default=False, nullable=False)

    # College / University Fields (optional, used only when applicable)
    university = Column(String(200), default="")
    college = Column(String(200), default="")
    degree = Column(String(100), default="")
    branch = Column(String(150), default="General Studies")
    semester = Column(Integer, default=1)
    academic_year = Column(String(50), default="2025-2026")
    year = Column(Integer, default=1)

    current_cgpa = Column(Float, default=0.0)
    target_cgpa = Column(Float, default=0.0)

    # Preferences & Diagnostics
    learning_goals = Column(Text, default='["Concept Mastery", "Exam Readiness"]')
    career_goals = Column(Text, default='[]')
    preferred_study_hours = Column(Float, default=2.0)
    preferred_learning_style = Column(String(50), default="Visual & Practical")
    weak_subjects = Column(Text, default='[]')
    strong_subjects = Column(Text, default='[]')

    learning_streak = Column(Integer, default=1)
    xp_points = Column(Integer, default=100)
    avatar_url = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="profile")
