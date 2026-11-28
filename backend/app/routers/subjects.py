"""
Subject Management Router with Engineering Subject Seeding & CRUD
"""
from typing import List
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.academic import Subject
from app.schemas.academic import SubjectCreate, SubjectUpdate, SubjectOut

router = APIRouter(prefix="/subjects", tags=["Subject Management"])

# Standard Engineering Subjects Seed Data for quick initialization
DEFAULT_ENGINEERING_SUBJECTS = [
    {
        "name": "Machine Learning Techniques",
        "code": "CSE3012",
        "credits": 4,
        "semester": 4,
        "difficulty": "Tough",
        "completion_percentage": 45.0,
        "color": "#6366f1",
        "description": "Supervised, unsupervised algorithms, loss optimization, neural networks."
    },
    {
        "name": "Theory of Computation",
        "code": "CSE2504",
        "credits": 4,
        "semester": 4,
        "difficulty": "Advanced",
        "completion_percentage": 60.0,
        "color": "#ec4899",
        "description": "Finite automata, regular expressions, context-free grammars, Turing machines."
    },
    {
        "name": "Data Analytics",
        "code": "CSE3105",
        "credits": 3,
        "semester": 4,
        "difficulty": "Intermediate",
        "completion_percentage": 75.0,
        "color": "#10b981",
        "description": "Descriptive & inferential statistics, pandas data pipeline, predictive modeling."
    },
    {
        "name": "Software Engineering",
        "code": "CSE2201",
        "credits": 3,
        "semester": 4,
        "difficulty": "Intermediate",
        "completion_percentage": 80.0,
        "color": "#f59e0b",
        "description": "Agile methodologies, SDLC, architectural patterns, CI/CD, testing."
    },
    {
        "name": "Unix and Shell Programming",
        "code": "CSE2110",
        "credits": 3,
        "semester": 4,
        "difficulty": "Beginner",
        "completion_percentage": 90.0,
        "color": "#06b6d4",
        "description": "Bash scripting, POSIX syscalls, grep/awk/sed text utilities, pipeline workflows."
    }
]


@router.get("", response_model=List[SubjectOut])
def get_subjects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve enrolled subjects for the student; auto-provisions engineering subjects if empty."""
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).order_by(Subject.created_at.asc()).all()

    if not subjects:
        # Seed student curriculum automatically with standard engineering courses
        for sub_data in DEFAULT_ENGINEERING_SUBJECTS:
            new_sub = Subject(
                user_id=current_user.id,
                **sub_data
            )
            db.add(new_sub)
        db.commit()
        subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()

    return subjects


@router.post("", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(
    data: SubjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a new custom academic course/subject."""
    subject = Subject(
        user_id=current_user.id,
        name=data.name.strip(),
        code=data.code.strip().upper(),
        credits=data.credits,
        semester=data.semester,
        difficulty=data.difficulty,
        completion_percentage=data.completion_percentage or 0.0,
        examination_date=data.examination_date,
        color=data.color or "#6366f1",
        description=data.description
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@router.put("/{subject_id}", response_model=SubjectOut)
def update_subject(
    subject_id: str,
    data: SubjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Edit existing subject with ownership check."""
    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found or access denied.")

    for field, val in data.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(subject, field, val)

    db.commit()
    db.refresh(subject)
    return subject


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(
    subject_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete subject and associated tasks with ownership check."""
    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found or access denied.")

    db.delete(subject)
    db.commit()
    return None
