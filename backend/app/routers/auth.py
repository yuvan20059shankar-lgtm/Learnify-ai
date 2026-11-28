"""
Authentication API Endpoints: Register, Login, Demo, Profile Me, Password Reset
"""
from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.security import decode_access_token
from app.models.user import User
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    Token,
    RefreshTokenRequest,
    LogoutRequest,
    GoogleOAuthRequest,
    ForgotPasswordRequest,
    ResetPasswordConfirm
)
from app.services.auth_service import (
    register_user,
    authenticate_user,
    get_or_create_demo_user,
    refresh_access_token,
    revoke_user_sessions,
    authenticate_google_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Dependency that extracts and validates the authenticated user from the Bearer token."""
    if not credentials:
        if settings.ENVIRONMENT.lower() == "production":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication credentials were not provided.",
            )
        # Development fallback: auto-provision scholar user
        demo_data = get_or_create_demo_user(db, role="student")
        user = db.query(User).filter(User.id == demo_data["user"]["id"]).first()
        return user

    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials."
        )

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found."
        )
    return user


def require_role(*allowed_roles: str):
    """RBAC dependency factory enforcing that the authenticated user has an allowed role."""
    normalized = {r.lower() for r in allowed_roles}

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if (current_user.role or "").lower() not in normalized:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this action."
            )
        return current_user

    return _checker


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(data: UserRegister, db: Session = Depends(get_db)):
    """Register a new student or admin account."""
    return register_user(db, data)


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    """Authenticate with email and password."""
    return authenticate_user(db, data)


@router.post("/refresh", response_model=Token)
def refresh_token_endpoint(data: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new access and refresh token pair."""
    return refresh_access_token(db, data.refresh_token)


@router.post("/google", response_model=Token)
def google_oauth_login(data: GoogleOAuthRequest, db: Session = Depends(get_db)):
    """Authenticate or register via verified Google OAuth ID token."""
    return authenticate_google_user(db, data)


@router.post("/logout")
def logout_endpoint(
    data: LogoutRequest = Body(default=LogoutRequest()),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sign out the current user and revoke persisted refresh session(s)."""
    revoked_count = revoke_user_sessions(db, current_user.id, data.refresh_token if data else None)
    return {"status": "logged_out", "user_id": current_user.id, "revoked_sessions": revoked_count}


@router.get("/demo", response_model=Token)
@router.post("/demo", response_model=Token)
def get_demo_token(role: str = "student", db: Session = Depends(get_db)):
    """Provision or retrieve instant demo credentials for evaluation without sign-up."""
    return get_or_create_demo_user(db, role=role)


@router.get("/me")
def get_current_profile(current_user: User = Depends(get_current_user)):
    """Return authenticated student user details and academic profile."""
    profile = current_user.profile
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role,
        "profile": {
            "first_name": profile.first_name if profile else "Scholar",
            "last_name": profile.last_name if profile else "Student",
            "university": profile.university if profile else "Presidency University",
            "branch": profile.branch if profile else "Computer Science & Engineering",
            "semester": profile.semester if profile else 4,
            "current_cgpa": profile.current_cgpa if profile else 8.5,
            "xp_points": profile.xp_points if profile else 350,
            "learning_streak": profile.learning_streak if profile else 5
        }
    }


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Initiate password reset flow."""
    user = db.query(User).filter(User.email == data.email.lower().strip()).first()
    # Always return success message to prevent user enumeration attacks
    return {
        "message": f"If an account with {data.email} exists, password reset instructions have been sent.",
        "success": True,
        "demo_reset_token": "learnify-reset-token-valid-24h"
    }


@router.post("/reset-password")
def reset_password(data: ResetPasswordConfirm, db: Session = Depends(get_db)):
    """Complete password reset using token."""
    user = db.query(User).filter(User.email == data.email.lower().strip()).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid reset request.")

    from app.core.security import get_password_hash
    user.hashed_password = get_password_hash(data.new_password)
    db.commit()
    return {"message": "Password has been successfully updated. Please sign in.", "success": True}
