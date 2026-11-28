"""
Learnify AI 2.0 - Phase 7 Examination Centre Schemas
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ExamGenerateRequest(BaseModel):
    title: Optional[str] = None
    subject_id: Optional[str] = None
    subject_name: str = Field(..., min_length=2)
    semester: int = Field(default=4, ge=1, le=12)
    unit: Optional[str] = None
    topics: List[str] = []
    duration_minutes: int = Field(default=60, ge=5, le=240)
    total_marks: float = Field(default=50.0, ge=5.0, le=200.0)
    question_types: List[str] = ["MCQ", "True or False", "Fill in the blanks", "Short Answer", "Numerical"]
    difficulty: str = "Medium"  # Easy, Medium, Hard, Adaptive
    pattern_name: str = "University Standard Pattern"


class AnswerItemInput(BaseModel):
    question_id: str
    answer_text: Optional[str] = None
    selected_options: Optional[List[str]] = None
    is_marked_for_review: bool = False


class ExamSubmitRequest(BaseModel):
    attempt_id: str
    time_spent_seconds: int = 0
    is_auto_submitted: bool = False
    answers: List[AnswerItemInput] = []


class EvaluateAnswerRequest(BaseModel):
    question_text: str = Field(..., min_length=5)
    student_answer: str = ""
    model_answer: str = Field(..., min_length=3)
    max_marks: float = Field(default=10.0, ge=1.0, le=50.0)
    rubric_keywords: Optional[List[str]] = None


class GenerateBankQuestionsRequest(BaseModel):
    subject_name: str
    unit: Optional[str] = None
    topic: str
    difficulty: str = "Medium"
    question_types: List[str] = ["MCQ", "Short Answer"]


class VivaStartRequest(BaseModel):
    subject_name: str = Field(..., min_length=2)
    topic: str = Field(..., min_length=2)
    difficulty: str = "Medium"


class VivaAnswerRequest(BaseModel):
    viva_session_id: str
    answer_text: str = Field(..., min_length=1)


class CodingSubmitRequest(BaseModel):
    problem_title: str = "Two Sum"
    language: str = "python"  # python, java, cpp
    source_code: str = Field(..., min_length=5)
