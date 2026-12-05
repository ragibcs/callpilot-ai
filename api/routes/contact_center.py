"""Human Contact Center API: Live DB-backed agent states, queues, AI-to-human handoff, validated call controls, supervisor monitor & SSE."""

import os
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from api.constants import PUBLIC_HOST
from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.contact_center.call_ownership import (
    assert_call_control_authorized,
    clear_call_ownership,
    register_call_ownership,
)
from api.services.contact_center.event_hub import cc_event_hub
from api.services.voice.freeswitch_esl import (
    ESLCommand,
    ESLCommandError,
    ESLConnectionError,
    FreeSWITCHESLClient,
    validate_call_uuid,
)
from api.utils.phone import normalize_phone_e164

router = APIRouter(prefix="/cc", tags=["contact-center"])

_esl = FreeSWITCHESLClient()


def get_esl_client() -> FreeSWITCHESLClient:
    return _esl


async def _execute_esl_or_error(esl: FreeSWITCHESLClient, cmd: ESLCommand) -> str | None:
    """Execute ESL command against live FreeSWITCH when FREESWITCH_ESL_EXECUTE=true."""
    if os.getenv("FREESWITCH_ESL_EXECUTE", "false").lower() != "true":
        return None
    try:
        return await esl.send_command(cmd)
    except ESLCommandError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"FreeSWITCH rejected ESL command: {exc}",
        ) from exc
    except ESLConnectionError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"FreeSWITCH ESL unreachable ({esl.host}:{esl.port}): {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"FreeSWITCH ESL error ({esl.host}:{esl.port}): {exc}",
        ) from exc


class AgentStateRequest(BaseModel):
    status: Literal["LOGGED_OUT", "NOT_READY", "READY", "ON_CALL", "ACW"]
    reason: str | None = Field(default=None, max_length=64)


class QueueCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    strategy: Literal[
        "LONGEST_IDLE_AGENT",
        "ROUND_ROBIN",
        "TOP_DOWN",
        "AGENT_WITH_LEAST_TALK_TIME",
        "AGENT_WITH_FEWEST_CALLS",
        "RANDOM",
    ] = "LONGEST_IDLE_AGENT"
    sla_seconds: int = Field(default=30, ge=5, le=600)


class HandoffRequest(BaseModel):
    call_uuid: str
    caller_phone: str
    queue_name: str
    ai_summary: str
    transcript: list[dict[str, str]] = Field(default_factory=list)
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"


class CallControlResponse(BaseModel):
    call_uuid: str
    action: str
    esl_command: str


class SupervisorMonitorRequest(BaseModel):
    supervisor_uuid: str
    mode: Literal["listen", "whisper", "barge"]


class DTMFRequest(BaseModel):
    digits: str


class TransferRequest(BaseModel):
    queue_name: str


class WrapUpRequest(BaseModel):
    disposition_code: str = Field(min_length=1, max_length=64)
    notes: str | None = None
    ai_draft_notes: str | None = None


@router.get("/agents/me/sip-credentials")
async def get_my_sip_credentials(
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    """Return WebRTC SIP WSS registration parameters for the authenticated human agent."""
    sip_domain = os.getenv("FREESWITCH_SIP_DOMAIN") or PUBLIC_HOST or "localhost"
    wss_url = os.getenv("FREESWITCH_WSS_URL") or f"wss://{sip_domain}:7443"
    ext = f"agent_{ctx.organization_id}_{ctx.user.id}"
    return {
        "wss_url": wss_url,
        "sip_uri": f"sip:{ext}@{sip_domain}",
        "extension": ext,
        "organization_id": ctx.organization_id,
    }


@router.patch("/agents/me/state")
async def update_my_state(
    payload: AgentStateRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    row = await db_client.upsert_agent_state(
        ctx.organization_id,
        ctx.user.id,
        status=payload.status,
        reason=payload.reason,
    )
    evt = cc_event_hub.publish(
        ctx.organization_id,
        "agent.state_changed",
        {
            "user_id": ctx.user.id,
            "status": row.status,
            "reason": row.reason,
        },
    )
    return {
        "user_id": row.user_id,
        "organization_id": row.organization_id,
        "status": row.status,
        "reason": row.reason,
        "event_id": evt.event_id,
    }


@router.get("/queues")
async def list_queues(
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    rows = await db_client.list_queues(ctx.organization_id)
    return [
        {
            "id": q.id,
            "organization_id": q.organization_id,
            "name": q.name,
            "strategy": q.strategy,
            "sla_seconds": q.sla_seconds,
            "is_active": q.is_active,
        }
        for q in rows
    ]


@router.post("/queues", status_code=201)
async def create_queue(
    payload: QueueCreateRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    q = await db_client.create_queue(
        ctx.organization_id,
        name=payload.name,
        strategy=payload.strategy,
        sla_seconds=payload.sla_seconds,
    )
    return {
        "id": q.id,
        "organization_id": q.organization_id,
        "name": q.name,
        "strategy": q.strategy,
        "sla_seconds": q.sla_seconds,
        "is_active": q.is_active,
    }


@router.post("/handoff")
async def trigger_ai_to_human_handoff(
    payload: HandoffRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        caller_e164 = normalize_phone_e164(payload.caller_phone)
        esl_cmd = esl.build_transfer_to_queue_command(
            call_uuid=payload.call_uuid,
            organization_id=ctx.organization_id,
            queue_name=payload.queue_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await _execute_esl_or_error(esl, esl_cmd)
    await register_call_ownership(
        payload.call_uuid,
        organization_id=ctx.organization_id,
        caller_e164=caller_e164,
        queue_name=payload.queue_name,
        state="queued",
    )
    evt = cc_event_hub.publish(
        ctx.organization_id,
        "handoff.incoming",
        {
            "call_uuid": payload.call_uuid,
            "caller_e164": caller_e164,
            "queue_name": payload.queue_name,
            "ai_summary": payload.ai_summary,
            "transcript": payload.transcript,
            "sentiment": payload.sentiment,
        },
    )
    return {
        "call_uuid": payload.call_uuid,
        "caller_e164": caller_e164,
        "queue_name": payload.queue_name,
        "esl_command": esl_cmd.format_api(),
        "event_id": evt.event_id,
    }


@router.post("/calls/{call_uuid}/hold", response_model=CallControlResponse)
async def hold_call(
    call_uuid: str,
    hold: bool = True,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        validate_call_uuid(call_uuid)
        cmd = esl.build_hold_command(call_uuid=call_uuid, hold=hold)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    await _execute_esl_or_error(esl, cmd)
    cc_event_hub.publish(
        ctx.organization_id,
        "call.hold_changed",
        {"call_uuid": call_uuid, "hold": hold},
    )
    return CallControlResponse(
        call_uuid=call_uuid, action="hold" if hold else "unhold", esl_command=cmd.format_api()
    )


@router.post("/calls/{call_uuid}/mute", response_model=CallControlResponse)
async def mute_call(
    call_uuid: str,
    mute: bool = True,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        validate_call_uuid(call_uuid)
        cmd = esl.build_mute_command(call_uuid=call_uuid, mute=mute)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    await _execute_esl_or_error(esl, cmd)
    return CallControlResponse(
        call_uuid=call_uuid, action="mute" if mute else "unmute", esl_command=cmd.format_api()
    )


@router.post("/calls/{call_uuid}/dtmf", response_model=CallControlResponse)
async def send_call_dtmf(
    call_uuid: str,
    payload: DTMFRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        validate_call_uuid(call_uuid)
        cmd = esl.build_dtmf_command(call_uuid=call_uuid, digits=payload.digits)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    await _execute_esl_or_error(esl, cmd)
    return CallControlResponse(call_uuid=call_uuid, action="dtmf", esl_command=cmd.format_api())


@router.post("/calls/{call_uuid}/transfer", response_model=CallControlResponse)
async def transfer_call(
    call_uuid: str,
    payload: TransferRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        validate_call_uuid(call_uuid)
        cmd = esl.build_transfer_to_queue_command(
            call_uuid=call_uuid,
            organization_id=ctx.organization_id,
            queue_name=payload.queue_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    await _execute_esl_or_error(esl, cmd)
    return CallControlResponse(call_uuid=call_uuid, action="transfer", esl_command=cmd.format_api())


@router.post("/calls/{call_uuid}/hangup", response_model=CallControlResponse)
async def hangup_call(
    call_uuid: str,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        validate_call_uuid(call_uuid)
        cmd = esl.build_hangup_command(call_uuid=call_uuid)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    await _execute_esl_or_error(esl, cmd)
    await clear_call_ownership(call_uuid)
    return CallControlResponse(call_uuid=call_uuid, action="hangup", esl_command=cmd.format_api())


@router.post("/calls/{call_uuid}/wrap-up")
async def submit_wrap_up(
    call_uuid: str,
    payload: WrapUpRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        validate_call_uuid(call_uuid)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    wrap = await db_client.create_wrap_up(
        ctx.organization_id,
        call_uuid=call_uuid,
        agent_user_id=ctx.user.id,
        disposition_code=payload.disposition_code,
        notes=payload.notes,
        ai_draft_notes=payload.ai_draft_notes,
    )
    evt = cc_event_hub.publish(
        ctx.organization_id,
        "call.wrapped_up",
        {
            "wrap_up_id": wrap.id,
            "call_uuid": call_uuid,
            "agent_user_id": ctx.user.id,
            "disposition_code": wrap.disposition_code,
            "notes": wrap.notes,
        },
    )
    return {
        "id": wrap.id,
        "call_uuid": call_uuid,
        "disposition_code": wrap.disposition_code,
        "event_id": evt.event_id,
    }


@router.post("/supervisor/calls/{call_uuid}/monitor", response_model=CallControlResponse)
async def supervisor_monitor_call(
    call_uuid: str,
    payload: SupervisorMonitorRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)),
    esl: FreeSWITCHESLClient = Depends(get_esl_client),
):
    try:
        validate_call_uuid(call_uuid)
        cmd = esl.build_supervisor_monitor_command(
            supervisor_uuid=payload.supervisor_uuid,
            target_call_uuid=call_uuid,
            mode=payload.mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await assert_call_control_authorized(call_uuid, ctx)
    await _execute_esl_or_error(esl, cmd)
    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action=f"supervisor.monitor_{payload.mode}",
        resource_type="call",
        resource_id=call_uuid,
        metadata_json={"mode": payload.mode},
        ip_address=ctx.ip_address,
    )
    return CallControlResponse(
        call_uuid=call_uuid, action=payload.mode, esl_command=cmd.format_api()
    )


@router.get("/events")
async def stream_contact_center_events(
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    parsed_id = int(last_event_id) if last_event_id and last_event_id.isdigit() else None
    return StreamingResponse(
        cc_event_hub.subscribe(ctx.organization_id, last_event_id=parsed_id),
        media_type="text/event-stream",
    )
