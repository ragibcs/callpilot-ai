"""5-role RBAC enforcement for CallPilot AI (SUPER_ADMIN, ORG_ADMIN, SUPERVISOR, AGENT, ANALYST)."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Callable

from fastapi import Depends, HTTPException, Request

from api.db import db_client
from api.db.models import UserModel
from api.services.auth.depends import get_user


class Role(StrEnum):
    SUPER_ADMIN = "SUPER_ADMIN"
    ORG_ADMIN = "ORG_ADMIN"
    SUPERVISOR = "SUPERVISOR"
    AGENT = "AGENT"
    ANALYST = "ANALYST"


@dataclass(frozen=True)
class AuthContext:
    user: UserModel
    organization_id: int
    role: Role
    is_superadmin: bool
    ip_address: str | None = None


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


async def get_auth_context(
    request: Request,
    user: UserModel = Depends(get_user),
) -> AuthContext:
    """Resolve verified tenant + RBAC role for the current authenticated user."""
    org_id = user.selected_organization_id
    if org_id is None:
        raise HTTPException(status_code=400, detail="No organization selected")

    if getattr(user, "is_superuser", False):
        return AuthContext(
            user=user,
            organization_id=org_id,
            role=Role.SUPER_ADMIN,
            is_superadmin=True,
            ip_address=_client_ip(request),
        )

    member = await db_client.get_member_by_user(org_id, user.id)
    if member is None:
        raise HTTPException(
            status_code=403,
            detail="User does not have an active role in this organization",
        )
    if not member.is_active:
        raise HTTPException(status_code=403, detail="Organization membership is inactive")

    is_sa = member.role == Role.SUPER_ADMIN.value
    if not is_sa:
        path = request.url.path if request is not None else ""
        is_recovery_path = path.startswith("/api/v1/billing") or path.startswith("/api/v1/auth")
        if not is_recovery_path and hasattr(db_client, "get_org_subscription"):
            try:
                sub = await db_client.get_org_subscription(org_id)
                if sub is not None and getattr(sub, "status", None) == "suspended":
                    raise HTTPException(
                        status_code=402,
                        detail="Organization subscription is suspended. Please settle billing to restore access.",
                    )
            except HTTPException:
                raise
            except Exception:
                pass

    return AuthContext(
        user=user,
        organization_id=org_id,
        role=Role(member.role),
        is_superadmin=is_sa,
        ip_address=_client_ip(request),
    )


def require_roles(*allowed_roles: Role) -> Callable[..., AuthContext]:
    """FastAPI dependency enforcing that the caller holds one of the allowed roles."""
    allowed_set = frozenset(allowed_roles)

    async def _checker(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if ctx.is_superadmin or ctx.role in allowed_set:
            return ctx
        raise HTTPException(
            status_code=403,
            detail=f"Role '{ctx.role.value}' is not permitted for this action",
        )

    return _checker
