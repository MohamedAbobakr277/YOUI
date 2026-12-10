from datetime import datetime
import re

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import UserDocument

_UPPERCASE_RE = re.compile(r"[A-Z]")
_LOWERCASE_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")


def _normalize_email_input(value: object) -> object:
    if isinstance(value, str):
        return value.strip().lower()
    return value


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128,
        description="At least 8 characters, including uppercase, lowercase, and a digit.",
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return _normalize_email_input(value)

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if value != value.strip() or not value.strip():
            raise ValueError("Password cannot start or end with whitespace.")
        if not _UPPERCASE_RE.search(value):
            raise ValueError("Password must include at least one uppercase letter.")
        if not _LOWERCASE_RE.search(value):
            raise ValueError("Password must include at least one lowercase letter.")
        if not _DIGIT_RE.search(value):
            raise ValueError("Password must include at least one digit.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return _normalize_email_input(value)


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    is_active: bool
    created_at: datetime

    @classmethod
    def from_user_doc(cls, user: UserDocument) -> "UserResponse":
        return cls(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            created_at=user.created_at,
        )


class AuthMessageResponse(BaseModel):
    message: str
