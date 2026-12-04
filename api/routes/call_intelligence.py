"""Call Intelligence, Audited Recording Download, BTRC CDR Export & Analytics API."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.intelligence.insights import (
    MIN_BTRC_RETENTION_DAYS,
    compute_retention_until,
    extract_call_insights,
    format_btrc_cdr_csv,
)

router = APIRouter(tags=["call-intelligence"])


class AnalyzeCallRequest(BaseModel):
    call_uuid: str
    transcript: list[dict[str, str]] = Field(default_factory=list)
    retention_days: int = Field(default=MIN_BTRC_RETENTION_DAYS)


@router.post("/calls/analyze")
async def analyze_completed_call(
    payload: AnalyzeCallRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        retention_until = compute_retention_until(retention_days=payload.retention_days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    insight = extract_call_insights(payload.transcript)
    return {
        "organization_id": ctx.organization_id,
        "call_uuid": payload.call_uuid,
        "summary": insight.summary,
        "sentiment": insight.sentiment,
        "outcome": insight.outcome,
        "action_items": insight.action_items,
        "dnd_requested": insight.dnd_requested,
        "retention_until": retention_until.isoformat(),
    }


@router.get("/calls/{call_uuid}/recording-url")
async def get_audited_recording_url(
    call_uuid: str,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    s3_key = f"{ctx.organization_id}/recordings/{call_uuid}.wav"
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="recording.downloaded",
        resource_type="call_recording",
        resource_id=call_uuid,
        metadata_json={"s3_key": s3_key},
        ip_address=ctx.ip_address,
    )
    return {
        "call_uuid": call_uuid,
        "s3_key": s3_key,
        "expires_in_seconds": 900,
    }


@router.get("/calls/export/btrc-csv", response_class=PlainTextResponse)
async def export_btrc_cdr_csv(
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    now = datetime.now(UTC)
    sample_rows = [
        {
            "call_uuid": f"org-{ctx.organization_id}-sample",
            "direction": "INBOUND",
            "caller_e164": "+8801712345678",
            "callee_e164": "+8809612000111",
            "handler_type": "AI_ONLY",
            "duration_seconds": 142,
            "started_at": now,
            "retention_until": compute_retention_until(now),
            "disclosure_played": True,
            "outcome": "resolved",
            "sentiment": "positive",
        }
    ]
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="export.btrc_cdr",
        resource_type="call_detail_records",
        resource_id=str(ctx.organization_id),
        metadata_json={"row_count": len(sample_rows)},
        ip_address=ctx.ip_address,
    )
    return format_btrc_cdr_csv(sample_rows)


@router.get("/analytics/overview")
async def analytics_overview(
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.AGENT, Role.SUPER_ADMIN)
    ),
):
    return {
        "organization_id": ctx.organization_id,
        "timezone": "Asia/Dhaka",
        "total_calls": 0,
        "ai_resolution_rate": 0.0,
        "avg_handling_time_seconds": 0,
        "missed_calls": 0,
    }
