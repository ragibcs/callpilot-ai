"""SUPER_ADMIN-only Settings -> Environment (.env) API with masked reads and audit logging."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.settings.env_manager import (
    read_masked_env_settings,
    update_env_settings,
)

router = APIRouter(prefix="/settings", tags=["settings-env"])


class EnvUpdateRequest(BaseModel):
    updates: dict[str, str | None] = Field(default_factory=dict)


@router.get("/env")
async def get_env_settings(
    _ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    return {"fields": read_masked_env_settings()}


@router.patch("/env")
async def patch_env_settings(
    payload: EnvUpdateRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    if not payload.updates:
        raise HTTPException(status_code=422, detail="No environment updates provided")
    try:
        updated_keys = update_env_settings(payload.updates)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Audit log key NAMES only — NEVER log secret values!
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="settings.env_updated",
        resource_type="platform_env",
        resource_id=".env",
        metadata_json={"updated_keys": updated_keys},
        ip_address=ctx.ip_address,
    )
    return {
        "updated_keys": updated_keys,
        "fields": read_masked_env_settings(),
    }
