from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

RoleLiteral = Literal["SUPER_ADMIN", "ORG_ADMIN", "SUPERVISOR", "AGENT", "ANALYST"]


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    name: str | None = None
    organization_name: str | None = None

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16)
    new_password: str = Field(min_length=8)


class UserResponse(BaseModel):
    id: int
    email: str | None
    name: str | None = None
    organization_id: int | None = None
    organization_name: str | None = None
    role: RoleLiteral = "ORG_ADMIN"
    onboarding_completed: bool = False
    provider_id: str | None = None


class AuthResponse(BaseModel):
    token: str
    user: UserResponse


class MessageResponse(BaseModel):
    message: str


class OrgOnboardingRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    industry: str | None = Field(default=None, max_length=100)
    timezone: str = Field(default="Asia/Dhaka", max_length=64)
    default_language: str = Field(default="bn-BD", max_length=32)
    mark_completed: bool = True


class OrgOnboardingResponse(BaseModel):
    organization_id: int
    name: str | None = None
    industry: str | None = None
    timezone: str
    default_language: str
    onboarding_completed: bool


class MemberInviteRequest(BaseModel):
    email: EmailStr
    name: str | None = None
    role: RoleLiteral = "AGENT"
    skills: list[str] = Field(default_factory=list)
    sip_extension: str | None = Field(default=None, max_length=32)


class MemberUpdateRequest(BaseModel):
    role: RoleLiteral | None = None
    skills: list[str] | None = None
    sip_extension: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None


class OrganizationMemberResponse(BaseModel):
    id: int
    organization_id: int
    user_id: int
    email: str | None = None
    role: RoleLiteral
    skills: list[str] = Field(default_factory=list)
    sip_extension: str | None = None
    is_active: bool
    created_at: datetime


class AuditLogResponse(BaseModel):
    id: int
    organization_id: int
    actor_user_id: int | None = None
    actor_email: str | None = None
    actor_role: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    ip_address: str | None = None
    created_at: datetime
