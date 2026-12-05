"""Live DB-backed Call Intelligence, Audited Recording Download, BTRC CDR Export & Analytics API."""

from datetime import datetime
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.intelligence.insights import (
    MIN_BTRC_RETENTION_DAYS,
    compute_retention_until,
    extract_call_insights,
    format_btrc_cdr_csv,
)
from api.services.storage import storage_fs
from api.utils.tenant_isolation import assert_tenant_s3_key, tenant_s3_key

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
            "transcript": r.transcript_json or [],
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
        recording_s3_key=tenant_s3_key(ctx.organization_id, "recordings", f"{payload.call_uuid}.wav"),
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
    cdr = await db_client.get_cdr_by_uuid(ctx.organization_id, call_uuid)
    if cdr is None:
        raise HTTPException(status_code=404, detail="Call recording not found for this organization")

    s3_key = assert_tenant_s3_key(
        ctx.organization_id,
        cdr.recording_s3_key or tenant_s3_key(ctx.organization_id, "recordings", f"{call_uuid}.wav"),
    )
    expires = 900
    signed_url = await storage_fs.aget_signed_url(s3_key, expiration=expires, use_internal_endpoint=False)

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
        "url": signed_url,
        "expires_in_seconds": expires,
    }


@router.get("/calls/export/btrc-csv")
async def export_btrc_cdr_csv(
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="export.btrc_cdr",
        resource_type="call_detail_records",
        resource_id=str(ctx.organization_id),
        metadata_json={
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat() if to_date else None,
        },
        ip_address=ctx.ip_address,
    )

    async def _stream_csv() -> AsyncIterator[str]:
        page_size = 500
        offset = 0
        first_page = True
        while True:
            cdrs = await db_client.list_cdrs(
                ctx.organization_id,
                limit=page_size,
                offset=offset,
                from_date=from_date,
                to_date=to_date,
            )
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
            csv_chunk = format_btrc_cdr_csv(rows)
            if first_page:
                yield csv_chunk
                first_page = False
            else:
                # Strip header line on subsequent pages
                lines = csv_chunk.splitlines(keepends=True)
                if len(lines) > 1:
                    yield "".join(lines[1:])
            if len(cdrs) < page_size:
                break
            offset += page_size

    return StreamingResponse(
        _stream_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="callpilot-btrc-cdr.csv"'},
    )


@router.get("/analytics/overview")
async def analytics_overview(
    range: str = Query(default="30d"),
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.AGENT, Role.SUPER_ADMIN)
    ),
):
    return await db_client.get_analytics_overview(ctx.organization_id, range_key=range)
