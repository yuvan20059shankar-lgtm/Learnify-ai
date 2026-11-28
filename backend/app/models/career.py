"""
Learnify AI 2.0 - Phase 8: AI Career & Placement Intelligence Models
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


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(200), default="Software Engineering Resume")
    template_name = Column(String(100), default="Modern ATS")
    full_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(50), nullable=True)
    location = Column(String(150), nullable=True)
    summary = Column(Text, nullable=True)

    education_json = Column(Text, default="[]")
    skills_json = Column(Text, default="[]")
    projects_json = Column(Text, default="[]")
    experience_json = Column(Text, default="[]")
    certifications_json = Column(Text, default="[]")
    achievements_json = Column(Text, default="[]")
    languages_json = Column(Text, default="[]")

    completion_score = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    updated_at = Column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)

    user = relationship("User", backref="resumes")
    versions = relationship("ResumeVersion", back_populates="resume", cascade="all, delete-orphan", order_by="ResumeVersion.version_number.desc()")


class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    resume_id = Column(String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, default=1)
    snapshot_json = Column(Text, nullable=False)
    note = Column(String(255), default="Saved version")
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    resume = relationship("Resume", back_populates="versions")


class CareerGoal(Base):
    __tablename__ = "career_goals"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role = Column(String(150), nullable=False)
    custom_description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="career_goals")


class CareerRoadmap(Base):
    __tablename__ = "career_roadmaps"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    target_role = Column(String(150), nullable=False)
    skills_json = Column(Text, default="[]")
    resources_json = Column(Text, default="[]")
    projects_json = Column(Text, default="[]")
    certifications_json = Column(Text, default="[]")
    milestones_json = Column(Text, default="[]")
    completion_percentage = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="career_roadmaps")


class CareerSkill(Base):
    __tablename__ = "career_skills"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name = Column(String(150), nullable=False, index=True)
    category = Column(String(100), default="Technical")
    proficiency_level = Column(String(50), default="Intermediate")
    verified_via_assessment = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="career_skills")


class SkillGap(Base):
    __tablename__ = "skill_gaps"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role = Column(String(150), nullable=False)
    missing_skill = Column(String(150), nullable=False)
    priority = Column(String(30), default="High")
    current_level = Column(String(50), default="None")
    required_level = Column(String(50), default="Proficient")
    recommended_action = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="skill_gaps")


class MockInterview(Base):
    __tablename__ = "mock_interviews"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    mode = Column(String(50), nullable=False, default="Technical")  # HR, Technical, Behavioural, Coding, Project-based
    target_role = Column(String(150), default="Software Developer")
    status = Column(String(30), default="Active")  # Active, Completed
    current_index = Column(Integer, default=1)
    total_questions = Column(Integer, default=4)
    average_score = Column(Float, default=0.0)
    feedback_summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="mock_interviews")
    questions = relationship("InterviewQuestion", back_populates="interview", cascade="all, delete-orphan", order_by="InterviewQuestion.question_order.asc()")
    answers = relationship("InterviewAnswer", back_populates="interview", cascade="all, delete-orphan")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    interview_id = Column(String(36), ForeignKey("mock_interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    question_order = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    focus_area = Column(String(100), default="Core Concepts")

    interview = relationship("MockInterview", back_populates="questions")


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    interview_id = Column(String(36), ForeignKey("mock_interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(String(36), ForeignKey("interview_questions.id", ondelete="SET NULL"), nullable=True)

    answer_text = Column(Text, nullable=False)
    technical_score = Column(Float, default=0.0)
    clarity_score = Column(Float, default=0.0)
    relevance_score = Column(Float, default=0.0)
    completeness_score = Column(Float, default=0.0)
    communication_score = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    feedback = Column(Text, nullable=False)
    is_practice_feedback = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    interview = relationship("MockInterview", back_populates="answers")


class ProjectRecommendation(Base):
    __tablename__ = "project_recommendations"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    target_role = Column(String(150), nullable=False)
    title = Column(String(200), nullable=False)
    problem_statement = Column(Text, nullable=False)
    tech_stack_json = Column(Text, default="[]")
    required_skills_json = Column(Text, default="[]")
    roadmap_steps_json = Column(Text, default="[]")
    expected_outcome = Column(Text, nullable=False)
    difficulty = Column(String(30), default="Intermediate")
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="project_recommendations")


class GitHubAnalysis(Base):
    __tablename__ = "github_analyses"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    github_username = Column(String(100), nullable=False)
    profile_url = Column(String(300), nullable=False)
    public_repos_count = Column(Integer, default=0)
    languages_json = Column(Text, default="{}")
    repos_summary_json = Column(Text, default="[]")
    readme_quality_score = Column(Float, default=0.0)
    portfolio_completeness_score = Column(Float, default=0.0)
    recommendations_json = Column(Text, default="[]")
    api_status = Column(String(50), default="success")
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="github_analyses")


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    job_title = Column(String(200), nullable=False)
    raw_text = Column(Text, nullable=False)
    required_skills_json = Column(Text, default="[]")
    preferred_skills_json = Column(Text, default="[]")
    experience_req = Column(String(200), nullable=True)
    education_req = Column(String(200), nullable=True)
    responsibilities_json = Column(Text, default="[]")
    student_match_score = Column(Float, default=0.0)
    prep_activities_json = Column(Text, default="[]")
    created_at = Column(DateTime(timezone=True), default=_utc_now)

    user = relationship("User", backref="job_descriptions")


class PlacementReadiness(Base):
    __tablename__ = "placement_readiness"

    id = Column(String(36), primary_key=True, default=_gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    overall_score = Column(Float, default=0.0)
    resume_score = Column(Float, default=0.0)
    skill_score = Column(Float, default=0.0)
    coding_score = Column(Float, default=0.0)
    interview_score = Column(Float, default=0.0)
    portfolio_score = Column(Float, default=0.0)
    roadmap_score = Column(Float, default=0.0)
    criteria_explanation = Column(Text, nullable=False)
    disclaimer = Column(Text, default="This readiness score is an estimated preparation metric and does not guarantee employment.")
    computed_at = Column(DateTime(timezone=True), default=_utc_now, index=True)

    user = relationship("User", backref="placement_readiness_records")
