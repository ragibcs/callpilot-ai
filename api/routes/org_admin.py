"""Tenant-scoped RBAC member management, onboarding, and immutable audit log APIs."""

import secrets

from fastapi import APIRouter, Depends, HTTPException, Query

from api.db import db_client
from api.schemas.auth import (
    AuditLogResponse,
    MemberInviteRequest,
    MemberUpdateRequest,
    OrganizationMemberResponse,
    OrgOnboardingRequest,
    OrgOnboardingResponse,
)
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.utils.auth import hash_password

router = APIRouter(prefix="/org", tags=["organization-admin"])


@router.patch("/onboarding", response_model=OrgOnboardingResponse)
async def complete_onboarding(
    payload: OrgOnboardingRequest,
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    org = await db_client.update_organization_onboarding(
        ctx.organization_id,
        name=payload.name,
        industry=payload.industry,
        timezone=payload.timezone,
        default_language=payload.default_language,
        mark_completed=payload.mark_completed,
    )
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")

    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="org.onboarding_updated",
        resource_type="organization",
        resource_id=str(org.id),
        metadata_json={
            "name": org.name,
            "industry": org.industry,
            "timezone": org.timezone,
            "default_language": org.default_language,
            "completed": org.onboarding_completed_at is not None,
        },
        ip_address=ctx.ip_address,
    )

    return OrgOnboardingResponse(
        organization_id=org.id,
        name=org.name,
        industry=org.industry,
        timezone=org.timezone,
        default_language=org.default_language,
        onboarding_completed=org.onboarding_completed_at is not None,
    )


@router.get("/members", response_model=list[OrganizationMemberResponse])
async def list_members(
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.SUPER_ADMIN)
    ),
):
    members = await db_client.list_organization_members(ctx.organization_id)
    return [
        OrganizationMemberResponse(
            id=m.id,
            organization_id=m.organization_id,
            user_id=m.user_id,
            email=m.user.email if m.user else None,
            role=m.role,
            skills=m.skills or [],
            sip_extension=m.sip_extension,
            is_active=m.is_active,
            created_at=m.created_at,
        )
        for m in members
    ]


@router.post("/members", response_model=OrganizationMemberResponse, status_code=201)
async def invite_member(
    payload: MemberInviteRequest,
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    if payload.role == Role.SUPER_ADMIN.value and not ctx.is_superadmin:
        raise HTTPException(
            status_code=403, detail="Only SUPER_ADMIN may assign SUPER_ADMIN role"
        )

    user = await db_client.get_user_by_email(payload.email)
    if user is None:
        temp_password = secrets.token_urlsafe(24)
        user = await db_client.create_user_with_email(
            email=payload.email,
            password_hash=hash_password(temp_password),
            name=payload.name,
        )
    await db_client.add_user_to_organization(user.id, ctx.organization_id)
    if user.selected_organization_id is None:
        await db_client.update_user_selected_organization(user.id, ctx.organization_id)

    member = await db_client.upsert_organization_member(
        ctx.organization_id,
        user.id,
        role=payload.role,
        skills=payload.skills,
        sip_extension=payload.sip_extension,
        is_active=True,
    )
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="member.invited",
        resource_type="organization_member",
        resource_id=str(member.id),
        metadata_json={"email": user.email, "role": member.role},
        ip_address=ctx.ip_address,
    )

    return OrganizationMemberResponse(
        id=member.id,
        organization_id=member.organization_id,
        user_id=member.user_id,
        email=user.email,
        role=member.role,
        skills=member.skills or [],
        sip_extension=member.sip_extension,
        is_active=member.is_active,
        created_at=member.created_at,
    )


@router.patch("/members/{member_id}", response_model=OrganizationMemberResponse)
async def update_member(
    member_id: int,
    payload: MemberUpdateRequest,
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    if payload.role == Role.SUPER_ADMIN.value and not ctx.is_superadmin:
        raise HTTPException(
            status_code=403, detail="Only SUPER_ADMIN may assign SUPER_ADMIN role"
        )

    existing = await db_client.get_member_by_id(ctx.organization_id, member_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Organization member not found")

    previous_role = existing.role
    updated = await db_client.update_organization_member(
        ctx.organization_id,
        member_id,
        role=payload.role,
        skills=payload.skills,
        sip_extension=payload.sip_extension,
        is_active=payload.is_active,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Organization member not found")

    action = "role.changed" if payload.role and payload.role != previous_role else "member.updated"
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action=action,
        resource_type="organization_member",
        resource_id=str(updated.id),
        metadata_json={
            "previous_role": previous_role,
            "new_role": updated.role,
            "is_active": updated.is_active,
        },
        ip_address=ctx.ip_address,
    )

    return OrganizationMemberResponse(
        id=updated.id,
        organization_id=updated.organization_id,
        user_id=updated.user_id,
        email=updated.user.email if updated.user else None,
        role=updated.role,
        skills=updated.skills or [],
        sip_extension=updated.sip_extension,
        is_active=updated.is_active,
        created_at=updated.created_at,
    )


@router.get("/audit-logs", response_model=list[AuditLogResponse])
async def list_audit_logs(
    action: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    logs = await db_client.list_audit_logs(
        ctx.organization_id,
        action=action,
        limit=limit,
        offset=offset,
    )
    return [
        AuditLogResponse(
            id=entry.id,
            organization_id=entry.organization_id,
            actor_user_id=entry.actor_user_id,
            actor_email=entry.actor.email if entry.actor else None,
            actor_role=entry.actor_role,
            action=entry.action,
            resource_type=entry.resource_type,
            resource_id=entry.resource_id,
            metadata_json=entry.metadata_json or {},
            ip_address=entry.ip_address,
            created_at=entry.created_at,
        )
        for entry in logs
    ]
