"""
Learnify AI 2.0 - Phase 5: AI Learning Brain & Personalized Recommendation Engine Models
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def _gen_uuid() -> str:
    return str(uuid.uuid4())


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LearningProfile(Base):
    """Stores the student's AI Learning DNA, clearly separating measured metrics from estimated characteristics."""
    __tablename__ = "learning_profiles"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    strong_subjects_json = Column(Text, default="[]")
    weak_subjects_json = Column(Text, default="[]")
    strong_topics_json = Column(Text, default="[]")
    weak_topics_json = Column(Text, default="[]")

    consistency_score = Column(Float, default=0.0)          # Measured: 0-100 based on study logs/tasks
    concept_understanding_score = Column(Float, default=0.0) # Measured: avg quiz/exam/flashcard accuracy
    revision_urgency_score = Column(Float, default=0.0)      # Estimated: 0-100
    improvement_trend = Column(String(50), default="Insufficient Data")  # Improving, Stable, Declining, Insufficient Data

    measured_metrics_json = Column(Text, default="{}")
    estimated_characteristics_json = Column(Text, default="{}")

    last_analyzed_at = Column(DateTime(timezone=True), default=_utc_now)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="learning_profile")


class LearningMetrics(Base):
    """Time-series snapshot of measured subject/global learning metrics."""
    __tablename__ = "learning_metrics"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    period_label = Column(String(50), nullable=False)  # e.g. "2026-W48" or "2026-11-26"
    quiz_accuracy = Column(Float, default=0.0)
    study_duration_minutes = Column(Integer, default=0)
    topic_completion_rate = Column(Float, default=0.0)
    revision_frequency = Column(Integer, default=0)
    session_count = Column(Integer, default=0)

    measured_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="learning_metrics")
    subject = relationship("Subject", backref="learning_metrics")


class TopicPerformance(Base):
    """Tracks measured performance per topic across quizzes, flashcards, and tutor checks."""
    __tablename__ = "topic_performances"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    topic_name = Column(String(200), nullable=False, index=True)
    attempts = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    accuracy_rate = Column(Float, default=0.0)       # 0-100
    confidence_level = Column(Float, default=50.0)   # 0-100
    mastery_status = Column(String(50), default="Developing")  # Needs Foundation, Developing, Proficient, Mastered
    difficulty = Column(String(30), default="Medium")
    last_practiced_at = Column(DateTime(timezone=True), default=_utc_now)

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="topic_performances")
    subject = relationship("Subject", backref="topic_performances")


class WeaknessRecord(Base):
    """Detected academic weaknesses derived from actual performance, errors, and incomplete topics."""
    __tablename__ = "weakness_records"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    topic_name = Column(String(200), nullable=False)
    weakness_level = Column(String(30), nullable=False, default="Moderate")  # Low, Moderate, High, Critical
    error_count = Column(Integer, default=0)
    accuracy_rate = Column(Float, default=0.0)
    reason = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False, index=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="weakness_records")
    subject = relationship("Subject", backref="weakness_records")


class KnowledgeGap(Base):
    """Prerequisite concept gaps blocking mastery of target syllabus topics."""
    __tablename__ = "knowledge_gaps"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    target_topic = Column(String(200), nullable=False)
    missing_prerequisite = Column(String(200), nullable=False)
    prerequisite_chain_json = Column(Text, default="[]")
    severity = Column(String(30), default="High")  # Low, Moderate, High, Critical
    status = Column(String(30), default="Open")    # Open, In Progress, Closed
    explanation = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="knowledge_gaps")
    subject = relationship("Subject", backref="knowledge_gaps")


class Recommendation(Base):
    """Hybrid personalized study recommendations with ranking metadata."""
    __tablename__ = "recommendations"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    title = Column(String(255), nullable=False)
    subject_name = Column(String(200), nullable=True)
    topic = Column(String(200), nullable=False)
    category = Column(String(50), default="continue_learning", index=True)  # continue_learning, weak_areas, revision, practice, resources, goals
    resource_type = Column(String(50), default="Revision Activity")
    resource_url = Column(String(500), nullable=True)
    resource_provider = Column(String(120), nullable=True)
    is_verified_resource = Column(Boolean, default=False, nullable=False)
    strategy_used = Column(String(100), default="Rule+Content+Performance")
    reason = Column(Text, nullable=False)
    difficulty_level = Column(String(30), default="Medium")
    estimated_minutes = Column(Integer, default=30)
    priority = Column(String(30), default="High")  # Low, Medium, High, Critical
    ml_rank_score = Column(Float, default=0.5)
    action_route = Column(String(255), nullable=True)  # Internal Learnify route e.g. /dashboard/notes
    is_saved = Column(Boolean, default=False, nullable=False, index=True)
    is_dismissed = Column(Boolean, default=False, nullable=False, index=True)
    is_completed = Column(Boolean, default=False, index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="recommendations")
    subject = relationship("Subject", backref="recommendations")
    feedbacks = relationship("RecommendationFeedback", back_populates="recommendation", cascade="all, delete-orphan")


class RecommendationFeedback(Base):
    """Student feedback on recommendations used to train/adjust ranking weights."""
    __tablename__ = "recommendation_feedbacks"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    recommendation_id = Column(String(36), ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    rating = Column(Integer, default=5)  # 1-5
    helpful = Column(Boolean, default=True)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    recommendation = relationship("Recommendation", back_populates="feedbacks")
    user = relationship("User", backref="recommendation_feedbacks")


class LearningPath(Base):
    """Goal-oriented personalized learning roadmap."""
    __tablename__ = "learning_paths"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    goal_title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    total_estimated_hours = Column(Float, default=12.0)
    completion_percentage = Column(Float, default=0.0)
    status = Column(String(30), default="Active")

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="learning_paths")
    subject = relationship("Subject", backref="learning_paths")
    steps = relationship("LearningPathStep", back_populates="learning_path", cascade="all, delete-orphan", order_by="LearningPathStep.step_order.asc()")


class LearningPathStep(Base):
    """Ordered milestone inside a personalized learning path."""
    __tablename__ = "learning_path_steps"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    learning_path_id = Column(String(36), ForeignKey("learning_paths.id", ondelete="CASCADE"), nullable=False, index=True)

    step_order = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    topic_name = Column(String(200), nullable=False)
    difficulty = Column(String(30), default="Medium")
    estimated_minutes = Column(Integer, default=60)
    status = Column(String(30), default="Upcoming")  # Completed, Current, Upcoming
    milestone_label = Column(String(100), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    learning_path = relationship("LearningPath", back_populates="steps")


class RevisionSchedule(Base):
    """Spaced repetition revision schedule for topics and concepts."""
    __tablename__ = "revision_schedules"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    topic_name = Column(String(200), nullable=False)
    difficulty = Column(String(30), default="Medium")  # Easy, Medium, Hard, Critical
    repetition_count = Column(Integer, default=0)
    last_performance_score = Column(Float, default=50.0)
    last_revised_at = Column(DateTime(timezone=True), nullable=True)
    next_revision_at = Column(DateTime(timezone=True), default=_utc_now, index=True)
    is_overridden = Column(Boolean, default=False)
    status = Column(String(30), default="Due")  # Due, Scheduled, Completed

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="revision_schedules")
    subject = relationship("Subject", backref="revision_schedules")


class LearningInsight(Base):
    """Data-backed personalized insight with supporting evidence."""
    __tablename__ = "learning_insights"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    category = Column(String(50), default="Progress")  # Progress, Accuracy, Revision, Consistency, Gap
    insight_text = Column(Text, nullable=False)
    supporting_data_json = Column(Text, default="{}")
    is_positive = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="learning_insights")
    subject = relationship("Subject", backref="learning_insights")


class StudyBuddyActivity(Base):
    """Daily Study Buddy check-ins, goals, and progress monitoring."""
    __tablename__ = "study_buddy_activities"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    date_key = Column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    daily_goal_minutes = Column(Integer, default=120)
    completed_minutes = Column(Integer, default=0)
    daily_quiz_completed = Column(Boolean, default=False)
    check_in_note = Column(Text, nullable=True)
    motivation_message = Column(Text, nullable=True)
    streak_at_checkin = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="study_buddy_activities")


class AdaptiveThresholdConfig(Base):
    """Administrator-configurable thresholds for the Adaptive Learning Engine."""
    __tablename__ = "adaptive_threshold_configs"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    beginner_max_score = Column(Float, default=40.0)
    intermediate_max_score = Column(Float, default=75.0)
    min_assessments_for_confidence = Column(Integer, default=2)
    updated_by = Column(String(36), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)
