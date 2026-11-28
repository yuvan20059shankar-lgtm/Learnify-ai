"""
Learnify AI - Interactive Quiz Session & Performance History Model
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from app.core.database import Base


def _gen_uuid():
    return str(uuid.uuid4())


def _utc_now():
    return datetime.now(timezone.utc)


class QuizSession(Base):
    __tablename__ = "quiz_sessions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    subject = Column(String(120), nullable=False, default="General Studies")
    topic = Column(String(200), nullable=False)
    education_level = Column(String(80), default="High School")
    question_type = Column(String(50), default="MCQ")
    difficulty = Column(String(30), default="Intermediate")

    time_limit_minutes = Column(Integer, default=15)
    marks_per_question = Column(Float, default=1.0)
    total_marks = Column(Float, default=5.0)
    instructions = Column(Text, nullable=True)

    questions_json = Column(Text, nullable=False, default="[]")
    answers_json = Column(Text, nullable=True)
    results_json = Column(Text, nullable=True)

    started_at = Column(DateTime(timezone=True), default=_utc_now)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    time_taken_seconds = Column(Integer, default=0)

    score = Column(Float, default=0.0)
    accuracy_percent = Column(Float, default=0.0)
    status = Column(String(20), default="active", index=True)  # active, submitted
    created_at = Column(DateTime(timezone=True), default=_utc_now)
