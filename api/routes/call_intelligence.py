"""Live DB-backed Call Intelligence, Audited Recording Download, BTRC CDR Export & Analytics API."""

from fastapi import APIRouter, Depends, HTTPException, Query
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
    direction: str = "INBOUND"
    caller_phone: str = "+8801712345678"
    callee_phone: str = "+8809612000111"
    handler_type: str = "AI_ONLY"
    duration_seconds: int = 0
    transcript: list[dict[str, str]] = Field(default_factory=list)
    retention_days: int = Field(default=MIN_BTRC_RETENTION_DAYS)


@router.get("/calls")
async def list_calls(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    rows = await db_client.list_cdrs(ctx.organization_id, limit=limit, offset=offset)
    return [
        {
            "id": r.id,
            "call_uuid": r.call_uuid,
            "direction": r.direction,
            "handler_type": r.handler_type,
            "caller_e164": r.caller_e164,
            "callee_e164": r.callee_e164,
            "duration_seconds": r.duration_seconds,
            "disclosure_played": r.disclosure_played,
            "retention_until": r.retention_until,
            "ai_summary": r.ai_summary,
            "sentiment": r.sentiment,
            "outcome": r.outcome,
            "started_at": r.started_at,
        }
        for r in rows
    ]


@router.post("/calls/analyze")
async def analyze_completed_call(
    payload: AnalyzeCallRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        compute_retention_until(retention_days=payload.retention_days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    insight = extract_call_insights(payload.transcript)
    cdr = await db_client.upsert_cdr(
        ctx.organization_id,
        call_uuid=payload.call_uuid,
        direction=payload.direction,
        caller_phone=payload.caller_phone,
        callee_phone=payload.callee_phone,
        handler_type=payload.handler_type,
        duration_seconds=payload.duration_seconds,
        recording_s3_key=f"{ctx.organization_id}/recordings/{payload.call_uuid}.wav",
        retention_days=payload.retention_days,
        transcript_json=payload.transcript,
        ai_summary=insight.summary,
        sentiment=insight.sentiment,
        outcome=insight.outcome,
        action_items_json=insight.action_items,
    )
    if insight.dnd_requested:
        await db_client.upsert_dnc_number(
            ctx.organization_id,
            raw_phone=payload.caller_phone,
            source="VOICE_OPTOUT",
            reason="Detected opt-out phrase in call transcript",
        )
    return {
        "organization_id": ctx.organization_id,
        "call_uuid": cdr.call_uuid,
        "summary": cdr.ai_summary,
        "sentiment": cdr.sentiment,
        "outcome": cdr.outcome,
        "action_items": cdr.action_items_json,
        "dnd_requested": insight.dnd_requested,
        "retention_until": cdr.retention_until.isoformat(),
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
    cdrs = await db_client.list_cdrs(ctx.organization_id, limit=200)
    rows = [
        {
            "call_uuid": r.call_uuid,
            "direction": r.direction,
            "caller_e164": r.caller_e164,
            "callee_e164": r.callee_e164,
            "handler_type": r.handler_type,
            "duration_seconds": r.duration_seconds,
            "started_at": r.started_at,
            "retention_until": r.retention_until,
            "disclosure_played": r.disclosure_played,
            "outcome": r.outcome,
            "sentiment": r.sentiment,
        }
        for r in cdrs
    ]
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="export.btrc_cdr",
        resource_type="call_detail_records",
        resource_id=str(ctx.organization_id),
        metadata_json={"row_count": len(rows)},
        ip_address=ctx.ip_address,
    )
    return format_btrc_cdr_csv(rows)


@router.get("/analytics/overview")
async def analytics_overview(
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.AGENT, Role.SUPER_ADMIN)
    ),
):
    return await db_client.get_analytics_overview(ctx.organization_id)
