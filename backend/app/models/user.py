from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserResponse(BaseModel):
    id: str
    email: str
    created_at: datetime
    is_active: bool

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class User(BaseModel):
    id: Optional[str] = None
    email: str
    password_hash: Optional[str] = None
    created_at: datetime
    is_active: bool
