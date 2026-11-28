"""
Learnify AI - Intelligent Study Planner Models (Goals & Daily/Weekly/Monthly Schedule Items)
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


def _gen_uuid():
    return str(uuid.uuid4())


def _utc_now():
    return datetime.now(timezone.utc)


class StudyGoal(Base):
    __tablename__ = "study_goals"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    subject = Column(String(120), nullable=False, default="General Studies")
    topics_json = Column(Text, default="[]")
    target_date = Column(String(30), nullable=True)  # YYYY-MM-DD
    daily_hours = Column(Float, default=2.0)
    priority = Column(String(20), default="Medium")  # Low, Medium, High, Critical
    status = Column(String(20), default="Active")    # Active, Completed
    progress_percent = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    schedule_items = relationship("StudyScheduleItem", back_populates="goal", cascade="all, delete-orphan")


class StudyScheduleItem(Base):
    __tablename__ = "study_schedule_items"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    goal_id = Column(String(36), ForeignKey("study_goals.id", ondelete="SET NULL"), nullable=True, index=True)
    plan_id = Column(String(36), ForeignKey("study_plans.id", ondelete="SET NULL"), nullable=True, index=True)

    period_type = Column(String(20), default="weekly", index=True)  # daily, weekly, monthly
    scheduled_date = Column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    subject = Column(String(120), nullable=False)
    topic = Column(String(200), nullable=False)
    learning_objectives = Column(Text, nullable=True)
    duration_minutes = Column(Integer, default=45)
    break_minutes = Column(Integer, default=10)
    priority = Column(String(20), default="Medium")
    difficulty = Column(String(30), default="Intermediate")
    recommended_activity = Column(String(100), default="Concept Study with AI Tutor")
    is_revision = Column(Boolean, default=False)
    status = Column(String(20), default="Pending", index=True)  # Pending, Completed, Missed
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    goal = relationship("StudyGoal", back_populates="schedule_items")
