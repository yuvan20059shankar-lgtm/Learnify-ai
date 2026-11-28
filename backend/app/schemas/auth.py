"""
Pydantic Schemas for Authentication & Universal Student Accounts
"""
from typing import List, Optional
from pydantic import BaseModel, EmailStr, ConfigDict, field_validator, model_validator
from app.core.security import validate_password_strength


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    confirm_password: Optional[str] = None
    full_name: Optional[str] = None
    first_name: Optional[str] = "Learner"
    last_name: Optional[str] = "Student"
    education_category: Optional[str] = "High School"
    preferred_language: Optional[str] = "English"
    grade_or_class: Optional[str] = None
    board: Optional[str] = None
    medium: Optional[str] = None
    exam_name: Optional[str] = None
    target_exam_date: Optional[str] = None
    preparation_level: Optional[str] = "Intermediate"
    skill_goals: Optional[List[str]] = None
    is_minor: Optional[bool] = False
    university: Optional[str] = ""
    branch: Optional[str] = "General Studies"
    semester: Optional[int] = 1
    role: Optional[str] = "student"  # 'student' or 'admin'

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        return validate_password_strength(v)

    @model_validator(mode="after")
    def check_passwords_match(self):
        if self.confirm_password is not None and self.confirm_password != self.password:
            raise ValueError("Password and confirm password do not match.")
        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: dict


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class GoogleOAuthRequest(BaseModel):
    id_token: str
    education_category: Optional[str] = "High School"
    preferred_language: Optional[str] = "English"


class UserOut(BaseModel):
    id: str
    email: str
    role: str
    is_active: bool
    profile: Optional[dict] = None

    model_config = ConfigDict(from_attributes=True)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordConfirm(BaseModel):
    email: EmailStr
    token: str
    new_password: str
