"""
Normalized Academic Models for Learnify AI 2.0
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class AcademicSemester(Base):
    __tablename__ = "academic_semesters"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_number = Column(Integer, nullable=False)
    academic_year = Column(String(50), default="2025-2026")
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    is_current = Column(Boolean, default=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="semesters")
    subjects = relationship("Subject", back_populates="semester_rel", cascade="all, delete-orphan")


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(String(36), ForeignKey("academic_semesters.id", ondelete="SET NULL"), nullable=True)

    name = Column(String(200), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # e.g. CSE2503, MAT2605, CSE2264
    credits = Column(Integer, default=4)
    semester = Column(Integer, default=4)
    difficulty = Column(String(30), default="Intermediate")  # Beginner, Intermediate, Advanced, Tough
    completion_percentage = Column(Float, default=0.0)
    examination_date = Column(DateTime, nullable=True)
    color = Column(String(30), default="#6366f1")
    description = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="subjects")
    semester_rel = relationship("AcademicSemester", back_populates="subjects")
    tasks = relationship("StudyTask", back_populates="subject_rel", cascade="all, delete-orphan")
    study_sessions = relationship("StudySession", back_populates="subject_rel", cascade="all, delete-orphan")
    timetable_entries = relationship("TimetableEntry", back_populates="subject_rel")
    academic_results = relationship("AcademicResult", back_populates="subject_rel")


class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    target_subject = Column(String(150), nullable=True)
    start_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    end_date = Column(DateTime, nullable=True)
    total_hours = Column(Float, default=10.0)
    status = Column(String(30), default="Active")  # Active, Completed, Paused

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="study_plans")
    tasks = relationship("StudyTask", back_populates="study_plan_rel")


class StudyTask(Base):
    __tablename__ = "study_tasks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)
    study_plan_id = Column(String(36), ForeignKey("study_plans.id", ondelete="SET NULL"), nullable=True)

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(String(30), default="Medium")  # Low, Medium, High, Critical
    status = Column(String(30), default="Pending")    # Pending, In Progress, Completed, Overdue
    deadline = Column(DateTime, nullable=True)
    estimated_minutes = Column(Integer, default=45)
    actual_minutes = Column(Integer, default=0)
    completed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="study_tasks")
    subject_rel = relationship("Subject", back_populates="tasks")
    study_plan_rel = relationship("StudyPlan", back_populates="tasks")
    study_sessions = relationship("StudySession", back_populates="task_rel")


class StudySession(Base):
    __tablename__ = "study_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    study_task_id = Column(String(36), ForeignKey("study_tasks.id", ondelete="SET NULL"), nullable=True)

    duration_minutes = Column(Integer, nullable=False, default=25)
    focus_score = Column(Integer, default=85)
    notes = Column(Text, nullable=True)
    date = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="study_sessions")
    subject_rel = relationship("Subject", back_populates="study_sessions")
    task_rel = relationship("StudyTask", back_populates="study_sessions")


class Timetable(Base):
    __tablename__ = "timetables"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_id = Column(String(36), ForeignKey("academic_semesters.id", ondelete="SET NULL"), nullable=True)

    name = Column(String(100), default="Semester Timetable")
    university = Column(String(200), default="Presidency University")
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="timetables")
    entries = relationship("TimetableEntry", back_populates="timetable_rel", cascade="all, delete-orphan")


class TimetableEntry(Base):
    __tablename__ = "timetable_entries"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    timetable_id = Column(String(36), ForeignKey("timetables.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)

    day_of_week = Column(String(20), nullable=False)  # Monday, Tuesday, Wednesday, Thursday, Friday, Saturday
    start_time = Column(String(10), nullable=False)   # "09:00"
    end_time = Column(String(10), nullable=False)     # "10:00"
    subject_name = Column(String(200), nullable=False)
    subject_code = Column(String(50), nullable=True)
    room = Column(String(50), nullable=True)          # e.g. "LT-204"
    professor = Column(String(100), nullable=True)
    entry_type = Column(String(30), default="Lecture") # Lecture, Lab, Tutorial, Free

    timetable_rel = relationship("Timetable", back_populates="entries")
    subject_rel = relationship("Subject", back_populates="timetable_entries")


class AcademicResult(Base):
    __tablename__ = "academic_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)

    subject_name = Column(String(150), nullable=False)
    exam_type = Column(String(50), default="Midterm")  # Quiz, Midterm, Endsem, Assignment
    marks_obtained = Column(Float, nullable=False)
    max_marks = Column(Float, default=100.0)
    semester = Column(Integer, default=4)
    examination_date = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="academic_results")
    subject_rel = relationship("Subject", back_populates="academic_results")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), default="study_reminder")  # study_reminder, exam_alert, achievement, system
    is_read = Column(Boolean, default=False, index=True)
    link_url = Column(String(300), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    user = relationship("User", back_populates="notifications")
