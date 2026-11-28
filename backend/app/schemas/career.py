"""
Learnify AI 2.0 - Phase 8 Career & Placement Intelligence Schemas
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class CareerRoleRequest(BaseModel):
    target_role: str = Field(..., min_length=2)


class ResumeCreateRequest(BaseModel):
    title: str = "Software Engineering Resume"
    template_name: str = "Modern ATS"
    full_name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=3)
    phone: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    education: List[Any] = []
    skills: List[str] = []
    projects: List[Any] = []
    experience: List[Any] = []
    certifications: List[Any] = []
    achievements: List[Any] = []
    languages: List[str] = []


class ATSCheckRequest(BaseModel):
    resume_text: str = Field(..., min_length=10)
    job_description: str = Field(..., min_length=10)
    job_title: str = "Target Role"


class InterviewStartRequest(BaseModel):
    mode: str = "Technical"  # HR, Technical, Behavioural, Coding, Project-based
    target_role: str = "Software Developer"


class InterviewAnswerRequest(BaseModel):
    interview_id: str
    answer_text: str = Field(..., min_length=1)


class GitHubAnalyzeRequest(BaseModel):
    github_url: str = Field(..., min_length=3)


class JobAnalyzeRequest(BaseModel):
    job_title: str = "Software Engineer"
    job_description: str = Field(..., min_length=15)
