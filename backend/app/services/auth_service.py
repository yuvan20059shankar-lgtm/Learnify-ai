"""
Authentication & Authorization Service (JWT, Session Revocation, Rate Limiting, Google OAuth)
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import time
import uuid
import httpx
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.core.config import settings
from app.models.user import User
from app.models.user_session import UserSession
from app.models.student_profile import StudentProfile, EDUCATION_CATEGORIES, CGPA_CATEGORIES
from app.schemas.auth import UserRegister, UserLogin, GoogleOAuthRequest
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_token,
)

# Sliding window login rate limiter (email -> list of failed attempt timestamps)
_LOGIN_FAILURES: dict[str, list[float]] = defaultdict(list)
_LOGIN_WINDOW_SECONDS = 60
_MAX_LOGIN_ATTEMPTS = 10


def _check_login_rate_limit(identifier: str) -> None:
    now = time.time()
    recent = [t for t in _LOGIN_FAILURES[identifier] if now - t < _LOGIN_WINDOW_SECONDS]
    _LOGIN_FAILURES[identifier] = recent
    if len(recent) >= _MAX_LOGIN_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please wait 60 seconds before trying again.",
        )


def _record_login_failure(identifier: str) -> None:
    _LOGIN_FAILURES[identifier].append(time.time())


def _issue_token_pair(db: Session, user: User, profile: StudentProfile | None) -> dict:
    token = create_access_token(subject=user.id, role=user.role)
    refresh = create_refresh_token(subject=user.id, role=user.role)
    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(refresh),
        is_revoked=False,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES),
    )
    db.add(session)
    db.commit()

    return {
        "access_token": token,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "full_name": profile.full_name if profile else "Scholar Student",
            "first_name": profile.first_name if profile else "Scholar",
            "last_name": profile.last_name if profile else "Student",
            "education_category": profile.education_category if profile else "High School",
            "preferred_language": (profile.medium if profile and profile.medium else "English"),
            "is_minor": bool(profile.is_minor) if profile else False,
            "uses_cgpa": bool(profile.uses_cgpa) if profile else False,
            "university": profile.university if profile else "",
            "branch": profile.branch if profile else "General Studies",
            "semester": profile.semester if profile else 1,
        },
    }


def register_user(db: Session, data: UserRegister) -> dict:
    """Register a new student or administrator with an academic profile."""
    existing = db.query(User).filter(User.email == data.email.lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists."
        )

    # Validate role
    role = "admin" if data.role and data.role.lower() == "admin" else "student"

    new_user = User(
        email=data.email.lower().strip(),
        hashed_password=get_password_hash(data.password),
        role=role,
        is_active=True
    )
    db.add(new_user)
    db.flush()

    category = data.education_category if data.education_category in EDUCATION_CATEGORIES else "High School"
    is_minor = bool(data.is_minor) or category in {"Primary School", "Middle School", "High School"}
    uses_cgpa = category in CGPA_CATEGORIES

    full_name = (data.full_name or "").strip()
    if full_name:
        parts = full_name.split(None, 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""
    else:
        first_name = data.first_name or "Learner"
        last_name = data.last_name or "Student"
        full_name = f"{first_name} {last_name}".strip()

    preferred_lang = data.medium or data.preferred_language or "English"

    # Create associated universal student profile
    profile = StudentProfile(
        user_id=new_user.id,
        full_name=full_name,
        first_name=first_name,
        last_name=last_name,
        education_category=category,
        grade_or_class=data.grade_or_class,
        board=data.board,
        medium=preferred_lang,
        exam_name=data.exam_name,
        target_exam_date=data.target_exam_date,
        preparation_level=data.preparation_level or "Intermediate",
        skill_goals=json.dumps(data.skill_goals or []),
        is_minor=is_minor,
        uses_cgpa=uses_cgpa,
        university=data.university or "",
        branch=data.branch or "General Studies",
        semester=data.semester or 1
    )
    db.add(profile)
    db.commit()
    db.refresh(new_user)

    return _issue_token_pair(db, new_user, profile)


def authenticate_user(db: Session, data: UserLogin) -> dict:
    """Authenticate student or admin and return signed JWT + persisted session."""
    email_norm = data.email.lower().strip()
    _check_login_rate_limit(email_norm)

    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(data.password, user.hashed_password):
        _record_login_failure(email_norm)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Please contact administrator."
        )

    _LOGIN_FAILURES.pop(email_norm, None)
    return _issue_token_pair(db, user, user.profile)


def get_or_create_demo_user(db: Session, role: str = "student") -> dict:
    """Provision or retrieve default demo scholar or admin for instant evaluation."""
    target_email = "scholar@learnify.ai" if role == "student" else "admin@learnify.ai"
    user = db.query(User).filter(User.email == target_email).first()

    if not user:
        user = User(
            email=target_email,
            hashed_password=get_password_hash("learnify2026"),
            role=role,
            is_active=True
        )
        db.add(user)
        db.flush()

        profile = StudentProfile(
            user_id=user.id,
            first_name="Scholar" if role == "student" else "Admin",
            last_name="Tutor" if role == "student" else "Officer",
            university="Presidency University",
            branch="Computer Science & Engineering (CSE)",
            semester=4,
            year=2,
            current_cgpa=8.65,
            career_goals=json.dumps(["Campus Placements (Software / Tech)", "Core Engineering"]),
            weak_subjects=json.dumps(["Fourier Series", "Compiler Design", "Dynamic Programming"]),
            strong_subjects=json.dumps(["Data Structures", "Python", "Logic Gates"]),
            preferred_study_hours=4.0,
            learning_streak=5,
            xp_points=420
        )
        db.add(profile)
        db.commit()
        db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role)
    refresh = create_refresh_token(subject=user.id, role=user.role)
    prof = user.profile

    return {
        "access_token": token,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "first_name": prof.first_name if prof else "Scholar",
            "last_name": prof.last_name if prof else "Student",
            "university": prof.university if prof else "Presidency University",
            "branch": prof.branch if prof else "Computer Science & Engineering",
            "semester": prof.semester if prof else 4
        }
    }


def refresh_access_token(db: Session, refresh_token: str) -> dict:
    """Validate a refresh token against persisted UserSession and rotate the session."""
    payload = decode_refresh_token(refresh_token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token."
        )
    token_hash = hash_token(refresh_token)
    session = db.query(UserSession).filter(UserSession.refresh_token_hash == token_hash).first()
    if session:
        if session.is_revoked:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session has been revoked. Please sign in again."
            )
        session.is_revoked = True
        session.revoked_at = datetime.now(timezone.utc)

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive."
        )
    return _issue_token_pair(db, user, user.profile)


def revoke_user_sessions(db: Session, user_id: str, refresh_token: str | None = None) -> int:
    """Revoke a specific refresh session or all active sessions for a user."""
    query = db.query(UserSession).filter(UserSession.user_id == user_id, UserSession.is_revoked == False)
    if refresh_token:
        query = query.filter(UserSession.refresh_token_hash == hash_token(refresh_token))
    sessions = query.all()
    now = datetime.now(timezone.utc)
    for s in sessions:
        s.is_revoked = True
        s.revoked_at = now
    db.commit()
    return len(sessions)


def authenticate_google_user(db: Session, data: GoogleOAuthRequest) -> dict:
    """Verify Google OAuth ID token via Google tokeninfo, link/create user safely, and issue JWT pair."""
    if not data.id_token or len(data.id_token.strip()) < 10:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Google ID token.")

    try:
        resp = httpx.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": data.id_token.strip()},
            timeout=10.0,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to reach Google OAuth verification service.",
        )

    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired Google OAuth token.")

    info = resp.json()
    if settings.GOOGLE_CLIENT_ID and info.get("aud") != settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google OAuth audience mismatch.")

    email = (info.get("email") or "").lower().strip()
    if not email or str(info.get("email_verified")).lower() != "true":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google account email is not verified.")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        full_name = (info.get("name") or email.split("@")[0]).strip()
        parts = full_name.split(None, 1)
        first_name = info.get("given_name") or parts[0]
        last_name = info.get("family_name") or (parts[1] if len(parts) > 1 else "")
        category = data.education_category if data.education_category in EDUCATION_CATEGORIES else "High School"

        user = User(
            email=email,
            hashed_password=get_password_hash(uuid.uuid4().hex + "Aa1!"),
            role="student",
            is_active=True,
            is_verified=True,
            profile_image=info.get("picture"),
        )
        db.add(user)
        db.flush()

        profile = StudentProfile(
            user_id=user.id,
            full_name=full_name,
            first_name=first_name,
            last_name=last_name,
            education_category=category,
            medium=data.preferred_language or "English",
            is_minor=category in {"Primary School", "Middle School", "High School"},
            uses_cgpa=category in CGPA_CATEGORIES,
            avatar_url=info.get("picture"),
        )
        db.add(profile)
        db.commit()
        db.refresh(user)
    elif not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    return _issue_token_pair(db, user, user.profile)
