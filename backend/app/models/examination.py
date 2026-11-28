"""
Learnify AI 2.0 - Phase 7: AI Examination Centre & Intelligent Assessment Models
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


class Examination(Base):
    __tablename__ = "examinations"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)

    title = Column(String(255), nullable=False)
    subject_name = Column(String(200), nullable=False)
    semester = Column(Integer, default=4)
    unit = Column(String(100), nullable=True)
    topics_json = Column(Text, default="[]")
    duration_minutes = Column(Integer, default=60)
    total_marks = Column(Float, default=50.0)
    difficulty = Column(String(30), default="Medium")  # Easy, Medium, Hard, Adaptive
    pattern_name = Column(String(100), default="University Standard Pattern")
    instructions = Column(Text, default="Read all questions carefully. Objective questions are scored deterministically.")
    is_adaptive = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="examinations")
    questions = relationship("ExaminationQuestion", back_populates="examination", cascade="all, delete-orphan", order_by="ExaminationQuestion.question_order.asc()")
    attempts = relationship("ExaminationAttempt", back_populates="examination", cascade="all, delete-orphan")


class ExaminationQuestion(Base):
    __tablename__ = "examination_questions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    examination_id = Column(String(36), ForeignKey("examinations.id", ondelete="CASCADE"), nullable=False, index=True)

    question_order = Column(Integer, nullable=False, default=1)
    question_type = Column(String(50), nullable=False, default="MCQ")  # MCQ, Multiple Select, True or False, Fill in the blanks, Short Answer, Long Answer, Numerical, Programming
    difficulty = Column(String(30), default="Medium")
    marks = Column(Float, default=2.0)
    question_text = Column(Text, nullable=False)
    options_json = Column(Text, default="[]")
    correct_answer = Column(Text, nullable=False)
    model_answer = Column(Text, nullable=True)
    explanation = Column(Text, nullable=True)
    rubric_keywords_json = Column(Text, default="[]")
    topic = Column(String(200), nullable=True)

    examination = relationship("Examination", back_populates="questions")


class ExaminationAttempt(Base):
    __tablename__ = "examination_attempts"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    examination_id = Column(String(36), ForeignKey("examinations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    status = Column(String(30), default="In Progress")  # In Progress, Submitted, Auto-Submitted
    started_at = Column(DateTime(timezone=True), default=_utc_now)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    time_spent_seconds = Column(Integer, default=0)

    total_score = Column(Float, default=0.0)
    max_score = Column(Float, default=0.0)
    percentage = Column(Float, default=0.0)
    adaptive_feedback = Column(Text, nullable=True)

    examination = relationship("Examination", back_populates="attempts")
    user = relationship("User", backref="examination_attempts")
    answers = relationship("StudentAnswer", back_populates="attempt", cascade="all, delete-orphan")


class StudentAnswer(Base):
    __tablename__ = "student_answers"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    attempt_id = Column(String(36), ForeignKey("examination_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(String(36), ForeignKey("examination_questions.id", ondelete="CASCADE"), nullable=False, index=True)

    answer_text = Column(Text, nullable=True)
    selected_options_json = Column(Text, default="[]")
    is_marked_for_review = Column(Boolean, default=False)
    is_objective_correct = Column(Boolean, nullable=True)
    marks_awarded = Column(Float, default=0.0)
    max_marks = Column(Float, default=0.0)
    is_ai_estimate = Column(Boolean, default=False)

    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    attempt = relationship("ExaminationAttempt", back_populates="answers")
    question = relationship("ExaminationQuestion")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_id = Column(String(36), ForeignKey("examination_attempts.id", ondelete="SET NULL"), nullable=True)
    question_id = Column(String(36), ForeignKey("examination_questions.id", ondelete="SET NULL"), nullable=True)

    question_text = Column(Text, nullable=False)
    student_answer_text = Column(Text, nullable=False)
    marks_obtained = Column(Float, default=0.0)
    max_marks = Column(Float, default=10.0)
    is_ai_estimate = Column(Boolean, default=True)
    rubric_breakdown_json = Column(Text, default="{}")
    missing_concepts_json = Column(Text, default="[]")
    incorrect_statements_json = Column(Text, default="[]")
    suggested_improvements = Column(Text, nullable=True)
    model_answer = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="evaluation_results")


class QuestionBank(Base):
    __tablename__ = "question_bank"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String(36), ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)

    subject_name = Column(String(200), nullable=False, index=True)
    unit = Column(String(100), nullable=True)
    topic = Column(String(200), nullable=True, index=True)
    difficulty = Column(String(30), default="Medium", index=True)
    question_type = Column(String(50), default="MCQ", index=True)
    marks = Column(Float, default=2.0)

    question_text = Column(Text, nullable=False)
    options_json = Column(Text, default="[]")
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    is_saved = Column(Boolean, default=True)
    attempts_count = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="question_bank_items")


class VivaSession(Base):
    __tablename__ = "viva_sessions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    subject_name = Column(String(200), nullable=False)
    topic = Column(String(200), nullable=False)
    difficulty = Column(String(30), default="Medium")
    status = Column(String(30), default="Active")  # Active, Completed
    current_question_index = Column(Integer, default=1)
    total_questions = Column(Integer, default=4)
    average_score = Column(Float, default=0.0)
    final_report_json = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="viva_sessions")
    messages = relationship("VivaMessage", back_populates="viva_session", cascade="all, delete-orphan", order_by="VivaMessage.created_at.asc()")


class VivaMessage(Base):
    __tablename__ = "viva_messages"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    viva_session_id = Column(String(36), ForeignKey("viva_sessions.id", ondelete="CASCADE"), nullable=False, index=True)

    role = Column(String(20), nullable=False)  # examiner, student
    content = Column(Text, nullable=False)
    score = Column(Float, nullable=True)
    feedback = Column(Text, nullable=True)
    follow_up_adapted = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), default=_utc_now)

    viva_session = relationship("VivaSession", back_populates="messages")


class PreviousQuestionPaper(Base):
    __tablename__ = "previous_question_papers"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    filename = Column(String(255), nullable=False)
    file_type = Column(String(30), nullable=False)
    subject_name = Column(String(200), default="General Engineering")
    extracted_questions_json = Column(Text, default="[]")
    topic_distribution_json = Column(Text, default="{}")
    repeated_concepts_json = Column(Text, default="[]")
    analysis_disclaimer = Column(Text, default="Topic frequencies reflect historical papers only and do not guarantee future examination appearance.")

    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="previous_question_papers")


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    problem_title = Column(String(200), nullable=False)
    language = Column(String(30), nullable=False, default="python")  # python, java, cpp
    source_code = Column(Text, nullable=False)
    status = Column(String(40), nullable=False)  # Passed, Failed, Error, Timeout, Sandbox Unavailable
    passed_cases = Column(Integer, default=0)
    total_cases = Column(Integer, default=0)
    execution_time_ms = Column(Float, default=0.0)
    stdout = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="coding_submissions")


class ExamReadiness(Base):
    __tablename__ = "exam_readiness"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    overall_readiness_score = Column(Float, default=0.0)
    syllabus_score = Column(Float, default=0.0)
    mock_exam_score = Column(Float, default=0.0)
    mastery_score = Column(Float, default=0.0)
    consistency_score = Column(Float, default=0.0)
    subject_readiness_json = Column(Text, default="[]")
    weak_topics_json = Column(Text, default="[]")
    revision_priorities_json = Column(Text, default="[]")
    disclaimer = Column(Text, default="Readiness score is an estimate derived from available syllabus, mock exam, and revision records.")

    computed_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="exam_readiness_records")
