"""
Learnify AI 2.0 - Phase 6 Academic Performance Prediction & Student Success Intelligence Schemas
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AcademicRecordCreate(BaseModel):
    semester: int = Field(..., ge=1, le=12)
    subject_id: Optional[str] = None
    subject_name: str = Field(..., min_length=2)
    subject_code: Optional[str] = None
    credits: float = Field(default=4.0, ge=0.5, le=10.0)
    internal_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    midterm_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    endterm_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    assignment_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    quiz_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    previous_semester_gpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    previous_cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    backlog_status: bool = False
    verified_by_student: bool = True


class AcademicRecordUpdate(BaseModel):
    semester: Optional[int] = Field(default=None, ge=1, le=12)
    subject_name: Optional[str] = None
    subject_code: Optional[str] = None
    credits: Optional[float] = Field(default=None, ge=0.5, le=10.0)
    internal_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    midterm_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    endterm_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    assignment_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    quiz_marks: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    backlog_status: Optional[bool] = None
    verified_by_student: Optional[bool] = None


class AcademicRecordOut(BaseModel):
    id: str
    user_id: str
    subject_id: Optional[str] = None
    semester: int
    subject_name: str
    subject_code: Optional[str] = None
    credits: float
    internal_marks: Optional[float] = None
    midterm_marks: Optional[float] = None
    endterm_marks: Optional[float] = None
    assignment_marks: Optional[float] = None
    quiz_marks: Optional[float] = None
    total_percentage: float
    grade_letter: str
    grade_point: float
    previous_semester_gpa: Optional[float] = None
    previous_cgpa: Optional[float] = None
    backlog_status: bool
    verified_by_student: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HypotheticalCourse(BaseModel):
    subject_name: str = "Hypothetical Subject"
    credits: float = Field(default=4.0, ge=0.5, le=10.0)
    grade_point: float = Field(default=8.0, ge=0.0, le=10.0)


class PredictCGPARequest(BaseModel):
    hypothetical_courses: Optional[List[HypotheticalCourse]] = None
    target_cgpa: float = Field(default=9.0, ge=0.0, le=10.0)


class PredictSubjectRequest(BaseModel):
    subject_name: str = Field(..., min_length=2)


class SimulatorSubjectInput(BaseModel):
    subject_name: str
    credits: float = Field(default=4.0, ge=0.5, le=10.0)
    internal_marks: Optional[float] = Field(default=80.0, ge=0.0, le=100.0)
    midterm_marks: Optional[float] = Field(default=75.0, ge=0.0, le=100.0)
    endterm_marks: Optional[float] = Field(default=78.0, ge=0.0, le=100.0)
    assignment_marks: Optional[float] = Field(default=85.0, ge=0.0, le=100.0)
    quiz_marks: Optional[float] = Field(default=80.0, ge=0.0, le=100.0)


class SimulatorRequest(BaseModel):
    scenario_name: str = "What-If Scenario"
    target_cgpa: float = Field(default=9.0, ge=0.0, le=10.0)
    courses: List[SimulatorSubjectInput]


class GradingRuleUpdate(BaseModel):
    university_name: Optional[str] = None
    scale_max: Optional[float] = Field(default=None, ge=4.0, le=10.0)
    internal_weight: Optional[float] = None
    midterm_weight: Optional[float] = None
    endterm_weight: Optional[float] = None
    assignment_weight: Optional[float] = None
    quiz_weight: Optional[float] = None
