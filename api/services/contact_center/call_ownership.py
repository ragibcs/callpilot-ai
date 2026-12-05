"""Active call ownership registry (Redis-backed with in-memory fallback + CDR lookup) for C2 IDOR protection."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from typing import Optional

from fastapi import HTTPException

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role


@dataclass
class CallOwnershipRecord:
    call_uuid: str
    organization_id: int
    assigned_agent_user_id: Optional[int] = None
    caller_e164: Optional[str] = None
    queue_name: Optional[str] = None
    state: str = "active"


_LOCAL_CALL_REGISTRY: dict[str, CallOwnershipRecord] = {}


def _redis_key(call_uuid: str) -> str:
    return f"callpilot:cc:call:{call_uuid}"


async def register_call_ownership(
    call_uuid: str,
    *,
    organization_id: int,
    assigned_agent_user_id: Optional[int] = None,
    caller_e164: Optional[str] = None,
    queue_name: Optional[str] = None,
    state: str = "active",
    ttl_seconds: int = 14400,
) -> CallOwnershipRecord:
    """Record or update active call ownership for server-side tenant & agent checks."""
    rec = CallOwnershipRecord(
        call_uuid=call_uuid,
        organization_id=organization_id,
        assigned_agent_user_id=assigned_agent_user_id,
        caller_e164=caller_e164,
        queue_name=queue_name,
        state=state,
    )
    _LOCAL_CALL_REGISTRY[call_uuid] = rec
    redis_url = os.getenv("REDIS_URL", "")
    if redis_url and not redis_url.startswith("redis://localhost"):
        try:
            import redis.asyncio as aioredis

            rc = aioredis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            await rc.set(_redis_key(call_uuid), json.dumps(asdict(rec)), ex=ttl_seconds)
            await rc.aclose()
        except Exception:
            pass
    return rec


async def assign_call_agent(call_uuid: str, organization_id: int, agent_user_id: int) -> None:
    existing = await get_call_ownership(call_uuid)
    if existing and existing.organization_id == organization_id:
        await register_call_ownership(
            call_uuid,
            organization_id=organization_id,
            assigned_agent_user_id=agent_user_id,
            caller_e164=existing.caller_e164,
            queue_name=existing.queue_name,
            state=existing.state,
        )


async def clear_call_ownership(call_uuid: str) -> None:
    _LOCAL_CALL_REGISTRY.pop(call_uuid, None)
    redis_url = os.getenv("REDIS_URL", "")
    if redis_url and not redis_url.startswith("redis://localhost"):
        try:
            import redis.asyncio as aioredis

            rc = aioredis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            await rc.delete(_redis_key(call_uuid))
            await rc.aclose()
        except Exception:
            pass


async def get_call_ownership(call_uuid: str) -> Optional[CallOwnershipRecord]:
    rec = _LOCAL_CALL_REGISTRY.get(call_uuid)
    if rec is not None:
        return rec
    redis_url = os.getenv("REDIS_URL", "")
    if redis_url and not redis_url.startswith("redis://localhost"):
        try:
            import redis.asyncio as aioredis

            rc = aioredis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            raw = await rc.get(_redis_key(call_uuid))
            await rc.aclose()
            if raw:
                data = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
                rec = CallOwnershipRecord(**data)
                _LOCAL_CALL_REGISTRY[call_uuid] = rec
                return rec
        except Exception:
            pass
    return None


async def assert_call_control_authorized(
    call_uuid: str,
    ctx: AuthContext,
    *,
    allow_cdr_fallback: bool = True,
) -> CallOwnershipRecord:
    """Verify `call_uuid` belongs to `ctx.organization_id` (404 otherwise) and check agent assignment."""
    rec = await get_call_ownership(call_uuid)
    if rec is None and allow_cdr_fallback and hasattr(db_client, "get_cdr_by_uuid"):
        try:
            cdr = await db_client.get_cdr_by_uuid(ctx.organization_id, call_uuid)
            if cdr is not None:
                rec = CallOwnershipRecord(
                    call_uuid=call_uuid,
                    organization_id=cdr.organization_id,
                    assigned_agent_user_id=None,
                    caller_e164=cdr.caller_e164,
                    state="completed",
                )
        except Exception:
            rec = None

    if rec is None or rec.organization_id != ctx.organization_id:
        raise HTTPException(status_code=404, detail="Call not found for this organization")

    if (
        ctx.role == Role.AGENT
        and rec.assigned_agent_user_id is not None
        and rec.assigned_agent_user_id != ctx.user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Agents may only control calls assigned to them",
        )

    return rec
