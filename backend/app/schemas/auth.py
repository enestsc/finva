"""
Auth Pydantic Şemaları — Request/Response validasyonu
"""

from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List
import uuid


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str

    @field_validator("full_name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("İsim boş olamaz.")
        return v.strip()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: Optional[str]
    avatar_url: Optional[str]
    plan: str

    model_config = {"from_attributes": True}


class WorkspaceResponse(BaseModel):
    id: uuid.UUID
    name: str
    category: str
    active_modules: List[str]
    company_name: Optional[str]

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    user: UserResponse
    workspace: Optional[WorkspaceResponse]
    message: str


class RefreshResponse(BaseModel):
    message: str


class MeResponse(BaseModel):
    user: UserResponse
    workspace: Optional[WorkspaceResponse]
