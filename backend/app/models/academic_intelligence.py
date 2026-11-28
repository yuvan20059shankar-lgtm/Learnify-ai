"""
Learnify AI 2.0 - Phase 6: Academic Performance Prediction & Student Success Intelligence Models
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


class GradingRuleConfig(Base):
    """Configurable university grading rules (10-point or 4-point scale + component weights)."""
    __tablename__ = "grading_rule_configs"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    university_name = Column(String(200), default="Presidency University (10-Point Scale)")
    scale_max = Column(Float, default=10.0)  # 10.0 or 4.0
    # Component weights summing to 1.0
    internal_weight = Column(Float, default=0.20)
    midterm_weight = Column(Float, default=0.25)
    endterm_weight = Column(Float, default=0.40)
    assignment_weight = Column(Float, default=0.10)
    quiz_weight = Column(Float, default=0.05)

    # JSON array of {min_pct, letter, point}
    grade_boundaries_json = Column(
        Text,
        default='[{"min_pct":90,"letter":"O","point":10},{"min_pct":80,"letter":"A+","point":9},{"min_pct":70,"letter":"A","point":8},{"min_pct":60,"letter":"B+","point":7},{"min_pct":50,"letter":"B","point":6},{"min_pct":40,"letter":"C","point":5},{"min_pct":0,"letter":"F","point":0}]'
    )
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="grading_rule_config")


class AcademicRecord(Base):
    """Detailed subject-level academic performance record entered manually or imported via CSV."""
    __tablename__ = "academic_records"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True)

    semester = Column(Integer, nullable=False, default=1, index=True)
    subject_name = Column(String(200), nullable=False)
    subject_code = Column(String(50), nullable=True)
    credits = Column(Float, nullable=False, default=4.0)

    internal_marks = Column(Float, nullable=True)     # Out of 100 (or percentage)
    midterm_marks = Column(Float, nullable=True)      # Out of 100
    endterm_marks = Column(Float, nullable=True)      # Out of 100
    assignment_marks = Column(Float, nullable=True)   # Out of 100
    quiz_marks = Column(Float, nullable=True)         # Out of 100

    total_percentage = Column(Float, nullable=False, default=0.0)
    grade_letter = Column(String(10), default="A")
    grade_point = Column(Float, nullable=False, default=8.0)

    previous_semester_gpa = Column(Float, nullable=True)
    previous_cgpa = Column(Float, nullable=True)
    backlog_status = Column(Boolean, default=False)
    verified_by_student = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="academic_records")
    subject = relationship("Subject", backref="academic_records")


class SemesterResult(Base):
    """Aggregated credit-weighted SGPA and cumulative CGPA per semester."""
    __tablename__ = "semester_results"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    semester = Column(Integer, nullable=False, index=True)
    total_credits = Column(Float, nullable=False, default=0.0)
    sgpa = Column(Float, nullable=False, default=0.0)
    cumulative_cgpa = Column(Float, nullable=False, default=0.0)
    backlogs_count = Column(Integer, default=0)
    grading_scale_name = Column(String(100), default="10-Point Scale")

    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="semester_results")
    subject_results = relationship("SubjectResult", back_populates="semester_result", cascade="all, delete-orphan")


class SubjectResult(Base):
    """Normalized subject outcome linked to a SemesterResult."""
    __tablename__ = "subject_results"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    semester_result_id = Column(String(36), ForeignKey("semester_results.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)

    subject_name = Column(String(200), nullable=False)
    credits = Column(Float, default=4.0)
    marks_percentage = Column(Float, default=0.0)
    grade_point = Column(Float, default=0.0)
    trend = Column(String(30), default="Stable")  # Improving, Stable, Declining

    semester_result = relationship("SemesterResult", back_populates="subject_results")
    user = relationship("User", backref="subject_results")


class PredictionHistory(Base):
    """Audit log of mathematical projections and ML predictions with limitations."""
    __tablename__ = "prediction_histories"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    prediction_type = Column(String(50), nullable=False)  # cgpa, semester, subject, classification
    target_name = Column(String(200), nullable=False)
    mathematical_projection = Column(Float, nullable=True)
    ml_prediction = Column(Float, nullable=True)
    classification_label = Column(String(50), nullable=True)  # Excellent, Good, Average, Needs Improvement
    model_used = Column(String(100), nullable=False)
    confidence_low = Column(Float, nullable=True)
    confidence_high = Column(Float, nullable=True)
    is_insufficient_data = Column(Boolean, default=False)
    limitations_note = Column(Text, nullable=True)
    features_snapshot_json = Column(Text, default="{}")

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="prediction_histories")


class AcademicRisk(Base):
    """Early-warning academic risk records backed by concrete student data."""
    __tablename__ = "academic_risks"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)

    risk_level = Column(String(30), nullable=False, default="Moderate")  # Low, Moderate, High, Critical
    risk_score = Column(Float, default=0.0)  # 0-100
    category = Column(String(80), nullable=False)
    warning_message = Column(Text, nullable=False)
    supporting_data_json = Column(Text, default="{}")
    is_acknowledged = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="academic_risks")


class MLModelMetadata(Base):
    """Stores real evaluation metrics (MAE, RMSE, R2, Accuracy, F1, Confusion Matrix) and model persistence paths."""
    __tablename__ = "ml_model_metadata"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    model_name = Column(String(100), nullable=False, index=True)
    model_type = Column(String(50), nullable=False)  # regression, classification, clustering
    training_samples = Column(Integer, default=0)
    features_used_json = Column(Text, default="[]")
    preprocessing_notes = Column(Text, nullable=True)
    metrics_json = Column(Text, default="{}")
    model_artifact_path = Column(String(500), nullable=True)
    limitations = Column(Text, nullable=True)
    trained_at = Column(DateTime(timezone=True), default=_utc_now)


class SimulationHistory(Base):
    """Persists What-If Academic Simulator scenarios."""
    __tablename__ = "simulation_histories"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    scenario_name = Column(String(200), default="What-If Simulation")
    inputs_json = Column(Text, default="{}")
    projected_sgpa = Column(Float, nullable=False)
    projected_cgpa = Column(Float, nullable=False)
    target_cgpa = Column(Float, default=9.0)
    target_delta = Column(Float, default=0.0)
    grading_rule_used = Column(String(100), default="10-Point Scale")

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="simulation_histories")
