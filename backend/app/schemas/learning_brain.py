"""
Learnify AI 2.0 - Phase 5 Learning Brain & Recommendation Engine Schemas
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class WeaknessRecordOut(BaseModel):
    id: str
    subject_id: Optional[str] = None
    topic_name: str
    weakness_level: str
    error_count: int
    accuracy_rate: float
    reason: str
    recommended_action: str
    is_resolved: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeGapOut(BaseModel):
    id: str
    subject_id: Optional[str] = None
    target_topic: str
    missing_prerequisite: str
    prerequisite_chain: List[str] = []
    severity: str
    status: str
    explanation: str
    created_at: datetime


class RecommendationOut(BaseModel):
    id: str
    subject_id: Optional[str] = None
    title: str
    subject_name: Optional[str] = None
    topic: str
    category: str = "continue_learning"
    resource_type: str
    resource_url: Optional[str] = None
    resource_provider: Optional[str] = None
    is_verified_resource: bool = False
    strategy_used: str
    reason: str
    difficulty_level: str
    estimated_minutes: int
    priority: str
    ml_rank_score: float
    action_route: Optional[str] = None
    is_saved: bool = False
    is_dismissed: bool = False
    is_completed: bool
    completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RecommendationFeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    helpful: bool = True
    comment: Optional[str] = None


class AdaptiveUpdateRequest(BaseModel):
    topic_name: str = Field(..., min_length=2)
    subject_id: Optional[str] = None
    attempts: int = Field(default=1, ge=1)
    correct_answers: int = Field(default=1, ge=0)
    confidence_level: float = Field(default=70.0, ge=0.0, le=100.0)
    difficulty: str = "Medium"


class AdaptiveThresholdsUpdate(BaseModel):
    beginner_max_score: float = Field(default=40.0, ge=10.0, le=60.0)
    intermediate_max_score: float = Field(default=75.0, ge=50.0, le=90.0)
    min_assessments_for_confidence: int = Field(default=2, ge=1, le=10)


class RevisionScheduleCreate(BaseModel):
    topic_name: str = Field(..., min_length=2)
    subject_id: Optional[str] = None
    difficulty: str = "Medium"
    performance_score: float = Field(default=70.0, ge=0.0, le=100.0)
    override_next_revision_at: Optional[datetime] = None


class RevisionScheduleOut(BaseModel):
    id: str
    subject_id: Optional[str] = None
    topic_name: str
    difficulty: str
    repetition_count: int
    last_performance_score: float
    last_revised_at: Optional[datetime] = None
    next_revision_at: datetime
    is_overridden: bool
    status: str

    model_config = ConfigDict(from_attributes=True)


class LearningPathGenerateRequest(BaseModel):
    goal_title: str = Field(..., min_length=3)
    subject_id: Optional[str] = None


class LearningPathStepOut(BaseModel):
    id: str
    step_order: int
    title: str
    topic_name: str
    difficulty: str
    estimated_minutes: int
    status: str
    milestone_label: Optional[str] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class LearningPathOut(BaseModel):
    id: str
    subject_id: Optional[str] = None
    goal_title: str
    description: Optional[str] = None
    total_estimated_hours: float
    completion_percentage: float
    status: str
    steps: List[LearningPathStepOut] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LearningInsightOut(BaseModel):
    id: str
    subject_id: Optional[str] = None
    category: str
    insight_text: str
    supporting_data: Dict[str, Any] = {}
    is_positive: bool
    created_at: datetime


class StudyBuddyCheckInRequest(BaseModel):
    completed_minutes: int = Field(default=30, ge=0, le=720)
    daily_goal_minutes: Optional[int] = Field(default=None, ge=15, le=720)
    daily_quiz_completed: bool = False
    check_in_note: Optional[str] = None
