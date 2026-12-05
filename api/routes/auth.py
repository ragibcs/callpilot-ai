import hashlib
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request

from api.constants import ENABLE_SIGNUP
from api.db import db_client
from api.db.base_client import reset_db_rls_context, set_db_rls_context
from api.db.models import UserModel
from api.enums import PostHogEvent
from api.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    SignupRequest,
    UserResponse,
)
from api.services.auth.depends import get_user, require_local_auth
from api.services.auth.rbac import Role
from api.services.email import send_password_reset_email
from api.services.organization_bootstrap import ensure_organization_bootstrapped
from api.services.posthog_client import capture_event
from api.services.posthog_tenant import tenant_properties
from api.utils.auth import create_jwt_token, hash_password, verify_password

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)


async def _build_user_response(user: UserModel, *, fallback_name: str | None = None) -> UserResponse:
    org_id = user.selected_organization_id
    role = Role.SUPER_ADMIN.value if getattr(user, "is_superuser", False) else Role.ORG_ADMIN.value
    org_name: str | None = None
    onboarding_completed = False

    if org_id is not None:
        org = await db_client.get_organization_by_id(org_id)
        if org is not None:
            org_name = getattr(org, "name", None)
            onboarding_completed = getattr(org, "onboarding_completed_at", None) is not None
        if not getattr(user, "is_superuser", False):
            member = await db_client.get_member_by_user(org_id, user.id)
            if member is not None:
                role = member.role

    return UserResponse(
        id=user.id,
        email=user.email,
        name=fallback_name,
        organization_id=org_id,
        organization_name=org_name,
        role=role,
        onboarding_completed=onboarding_completed,
        provider_id=user.provider_id,
    )


async def _register_user(request: SignupRequest, http_request: Request) -> AuthResponse:
    if not ENABLE_SIGNUP:
        raise HTTPException(status_code=403, detail="Signup is disabled")

    existing_user = await db_client.get_user_by_email(request.email)
    if existing_user:
        raise HTTPException(status_code=409, detail="Email already registered")

    hashed = hash_password(request.password)
    user = await db_client.create_user_with_email(
        email=request.email,
        password_hash=hashed,
        name=request.name,
    )

    org_provider_id = f"org_{user.provider_id}"
    organization, _ = await db_client.get_or_create_organization_by_provider_id(
        org_provider_id=org_provider_id, user_id=user.id
    )
    if request.organization_name:
        await db_client.update_organization_onboarding(
            organization.id, name=request.organization_name, mark_completed=False
        )

    await db_client.add_user_to_organization(user.id, organization.id)
    await db_client.update_user_selected_organization(user.id, organization.id)
    await db_client.upsert_organization_member(
        organization.id,
        user.id,
        role=Role.ORG_ADMIN.value,
    )
    await db_client.create_audit_log(
        organization.id,
        actor_user_id=user.id,
        actor_role=Role.ORG_ADMIN.value,
        action="org.registered",
        resource_type="organization",
        resource_id=str(organization.id),
        metadata_json={"email": user.email},
        ip_address=http_request.client.host if http_request.client else None,
    )

    tokens = set_db_rls_context(organization.id, is_superadmin=False)
    try:
        await ensure_organization_bootstrapped(
            organization.id,
            created_by=user.provider_id,
        )
    finally:
        reset_db_rls_context(tokens)

    token = create_jwt_token(user.id, request.email)
    capture_event(
        distinct_id=str(user.provider_id),
        event=PostHogEvent.SIGNED_UP,
        properties={
            **await tenant_properties(organization.id),
            "auth_provider": "local",
        },
    )

    user.selected_organization_id = organization.id
    return AuthResponse(
        token=token,
        user=await _build_user_response(user, fallback_name=request.name),
    )


@router.post(
    "/signup",
    response_model=AuthResponse,
    dependencies=[Depends(require_local_auth)],
)
async def signup(request: SignupRequest, http_request: Request):
    return await _register_user(request, http_request)


@router.post(
    "/register",
    response_model=AuthResponse,
    dependencies=[Depends(require_local_auth)],
)
async def register(request: SignupRequest, http_request: Request):
    return await _register_user(request, http_request)


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(require_local_auth)],
)
async def login(request: LoginRequest):
    user = await db_client.get_user_by_email(request.email)
    if not user or not user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_jwt_token(user.id, user.email)

    capture_event(
        distinct_id=str(user.provider_id),
        event=PostHogEvent.SIGNED_IN,
        properties={
            **await tenant_properties(user.selected_organization_id),
            "auth_provider": "local",
        },
    )

    return AuthResponse(
        token=token,
        user=await _build_user_response(user),
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(require_local_auth)],
)
async def forgot_password(request: ForgotPasswordRequest):
    """Issue a single-use password reset token without leaking account existence."""
    user = await db_client.get_user_by_email(request.email)
    if user is not None:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        await db_client.create_password_reset_token(user.id, token_hash)
        await send_password_reset_email(user.email, raw_token)
    return MessageResponse(
        message="If an account exists for that email, password reset instructions have been prepared."
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(require_local_auth)],
)
async def reset_password(request: ResetPasswordRequest):
    token_hash = hashlib.sha256(request.token.encode("utf-8")).hexdigest()
    updated_user = await db_client.consume_password_reset_token(
        token_hash=token_hash,
        new_password_hash=hash_password(request.new_password),
    )
    if updated_user is None:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    return MessageResponse(message="Password updated successfully.")


@router.get("/me", response_model=UserResponse)
async def get_current_user(user: UserModel = Depends(get_user)):
    return await _build_user_response(user)
