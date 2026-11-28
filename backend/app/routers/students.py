"""
Student Profile & Preferences Router
"""
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash
from app.routers.auth import get_current_user
from app.models.user import User, UserPreferences
from app.models.student_profile import StudentProfile, EDUCATION_CATEGORIES, CGPA_CATEGORIES
from app.schemas.student import (
    StudentProfileOut,
    StudentProfileUpdate,
    UserPreferencesOut,
    UserPreferencesUpdate,
    PasswordChangeRequest
)

router = APIRouter(prefix="/students", tags=["Student Profile Management"])


def _format_profile_out(profile: StudentProfile, email: str) -> dict:
    def parse_list(val, default):
        if not val:
            return default
        try:
            parsed = json.loads(val)
            return parsed if isinstance(parsed, list) else default
        except Exception:
            return [x.strip() for x in str(val).split(",") if x.strip()] or default

    return {
        "id": profile.id,
        "user_id": profile.user_id,
        "full_name": profile.full_name or f"{profile.first_name} {profile.last_name}".strip(),
        "first_name": profile.first_name,
        "last_name": profile.last_name,
        "student_id": profile.student_id,
        "email": email,
        "phone_number": profile.phone_number,
        "education_category": profile.education_category or "High School",
        "grade_or_class": profile.grade_or_class,
        "board": profile.board,
        "medium": profile.medium,
        "exam_name": profile.exam_name,
        "target_exam_date": profile.target_exam_date,
        "preparation_level": profile.preparation_level or "Intermediate",
        "skill_goals": parse_list(profile.skill_goals, []),
        "is_minor": bool(profile.is_minor),
        "uses_cgpa": bool(profile.uses_cgpa),
        "university": profile.university or "",
        "college": profile.college or "",
        "degree": profile.degree or "",
        "branch": profile.branch or "General Studies",
        "semester": profile.semester,
        "academic_year": profile.academic_year,
        "year": profile.year,
        "current_cgpa": profile.current_cgpa,
        "target_cgpa": profile.target_cgpa,
        "learning_goals": parse_list(profile.learning_goals, ["Concept Mastery"]),
        "preferred_study_hours": profile.preferred_study_hours,
        "preferred_learning_style": profile.preferred_learning_style,
        "weak_subjects": parse_list(profile.weak_subjects, []),
        "strong_subjects": parse_list(profile.strong_subjects, []),
        "learning_streak": profile.learning_streak,
        "xp_points": profile.xp_points,
        "avatar_url": profile.avatar_url
    }


@router.get("/profile", response_model=StudentProfileOut)
def get_student_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve full student profile for the authenticated student."""
    profile = current_user.profile
    if not profile:
        profile = StudentProfile(
            user_id=current_user.id,
            first_name="Scholar",
            last_name="Student",
            university="Presidency University"
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return _format_profile_out(profile, current_user.email)


@router.put("/profile", response_model=StudentProfileOut)
def update_student_profile(
    data: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update student academic profile details."""
    profile = current_user.profile
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    if data.full_name is not None:
        profile.full_name = data.full_name
        parts = data.full_name.split(" ", 1)
        profile.first_name = parts[0]
        profile.last_name = parts[1] if len(parts) > 1 else ""
    elif data.first_name is not None:
        profile.first_name = data.first_name
        if data.last_name is not None:
            profile.last_name = data.last_name
        profile.full_name = f"{profile.first_name} {profile.last_name}".strip()

    if data.education_category is not None and data.education_category in EDUCATION_CATEGORIES:
        profile.education_category = data.education_category
        if data.uses_cgpa is None:
            profile.uses_cgpa = data.education_category in CGPA_CATEGORIES
        if data.is_minor is None and data.education_category in {"Primary School", "Middle School", "High School"}:
            profile.is_minor = True
    if data.grade_or_class is not None:
        profile.grade_or_class = data.grade_or_class
    if data.board is not None:
        profile.board = data.board
    if data.medium is not None:
        profile.medium = data.medium
    if data.exam_name is not None:
        profile.exam_name = data.exam_name
    if data.target_exam_date is not None:
        profile.target_exam_date = data.target_exam_date
    if data.preparation_level is not None:
        profile.preparation_level = data.preparation_level
    if data.skill_goals is not None:
        profile.skill_goals = json.dumps(data.skill_goals)
    if data.is_minor is not None:
        profile.is_minor = data.is_minor
    if data.uses_cgpa is not None:
        profile.uses_cgpa = data.uses_cgpa
    if data.weak_subjects is not None:
        profile.weak_subjects = json.dumps(data.weak_subjects)
    if data.strong_subjects is not None:
        profile.strong_subjects = json.dumps(data.strong_subjects)
    if data.student_id is not None:
        profile.student_id = data.student_id
    if data.phone_number is not None:
        profile.phone_number = data.phone_number
    if data.university is not None:
        profile.university = data.university
    if data.college is not None:
        profile.college = data.college
    if data.degree is not None:
        profile.degree = data.degree
    if data.branch is not None:
        profile.branch = data.branch
    if data.semester is not None:
        profile.semester = data.semester
    if data.academic_year is not None:
        profile.academic_year = data.academic_year
    if data.year is not None:
        profile.year = data.year
    if data.current_cgpa is not None:
        profile.current_cgpa = data.current_cgpa
    if data.target_cgpa is not None:
        profile.target_cgpa = data.target_cgpa
    if data.preferred_study_hours is not None:
        profile.preferred_study_hours = data.preferred_study_hours
    if data.preferred_learning_style is not None:
        profile.preferred_learning_style = data.preferred_learning_style
    if data.learning_goals is not None:
        profile.learning_goals = json.dumps(data.learning_goals)
    if data.avatar_url is not None:
        profile.avatar_url = data.avatar_url

    db.commit()
    db.refresh(profile)
    return _format_profile_out(profile, current_user.email)


@router.get("/preferences", response_model=UserPreferencesOut)
def get_user_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve personal learning & theme preferences."""
    pref = current_user.preferences
    if not pref:
        pref = UserPreferences(user_id=current_user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


@router.patch("/preferences", response_model=UserPreferencesOut)
def update_user_preferences(
    data: UserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update notification and interface preferences."""
    pref = current_user.preferences
    if not pref:
        pref = UserPreferences(user_id=current_user.id)
        db.add(pref)

    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(pref, field, val)

    db.commit()
    db.refresh(pref)
    return pref


@router.delete("/learning-history")
def clear_learning_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Privacy control: allow students to clear their AI conversations and adaptive learning history."""
    from app.models.ai_learning import AIConversation
    from app.models.learning_brain import TopicPerformance, WeaknessRecord, KnowledgeGap, LearningProfile

    deleted_convs = db.query(AIConversation).filter(AIConversation.user_id == current_user.id).delete()
    db.query(TopicPerformance).filter(TopicPerformance.user_id == current_user.id).delete()
    db.query(WeaknessRecord).filter(WeaknessRecord.user_id == current_user.id).delete()
    db.query(KnowledgeGap).filter(KnowledgeGap.user_id == current_user.id).delete()
    db.query(LearningProfile).filter(LearningProfile.user_id == current_user.id).delete()
    db.commit()
    return {"status": "cleared", "deleted_conversations": deleted_convs}


@router.post("/change-password")
def change_password(
    data: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Secure password change with validation of previous password."""
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password does not match."
        )

    current_user.hashed_password = get_password_hash(data.new_password)
    db.commit()
    return {"message": "Password changed successfully.", "success": True}
