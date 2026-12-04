"""Human Contact Center API: Agent states, queues, AI-to-human handoff, call controls, supervisor monitor & SSE."""

from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.contact_center.event_hub import cc_event_hub
from api.services.voice.freeswitch_esl import FreeSWITCHESLClient
from api.utils.phone import normalize_phone_e164

router = APIRouter(prefix="/cc", tags=["contact-center"])

_esl = FreeSWITCHESLClient()


class AgentStateRequest(BaseModel):
    status: Literal["LOGGED_OUT", "NOT_READY", "READY", "ON_CALL", "ACW"]
    reason: str | None = Field(default=None, max_length=64)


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


class WrapUpRequest(BaseModel):
    disposition_code: str = Field(min_length=1, max_length=64)
    notes: str | None = None
    ai_draft_notes: str | None = None


@router.patch("/agents/me/state")
async def update_my_state(
    payload: AgentStateRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    evt = cc_event_hub.publish(
        ctx.organization_id,
        "agent.state_changed",
        {
            "user_id": ctx.user.id,
            "status": payload.status,
            "reason": payload.reason,
        },
    )
    return {
        "user_id": ctx.user.id,
        "organization_id": ctx.organization_id,
        "status": payload.status,
        "reason": payload.reason,
        "event_id": evt.event_id,
    }


@router.post("/handoff")
async def trigger_ai_to_human_handoff(
    payload: HandoffRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        caller_e164 = normalize_phone_e164(payload.caller_phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    esl_cmd = _esl.build_transfer_to_queue_command(
        call_uuid=payload.call_uuid,
        organization_id=ctx.organization_id,
        queue_name=payload.queue_name,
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
):
    cmd = _esl.build_hold_command(call_uuid=call_uuid, hold=hold)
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
):
    cmd = _esl.build_mute_command(call_uuid=call_uuid, mute=mute)
    return CallControlResponse(
        call_uuid=call_uuid, action="mute" if mute else "unmute", esl_command=cmd.format_api()
    )


@router.post("/calls/{call_uuid}/wrap-up")
async def submit_wrap_up(
    call_uuid: str,
    payload: WrapUpRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    evt = cc_event_hub.publish(
        ctx.organization_id,
        "call.wrapped_up",
        {
            "call_uuid": call_uuid,
            "agent_user_id": ctx.user.id,
            "disposition_code": payload.disposition_code,
            "notes": payload.notes,
        },
    )
    return {"call_uuid": call_uuid, "disposition_code": payload.disposition_code, "event_id": evt.event_id}


@router.post("/supervisor/calls/{call_uuid}/monitor", response_model=CallControlResponse)
async def supervisor_monitor_call(
    call_uuid: str,
    payload: SupervisorMonitorRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    cmd = _esl.build_supervisor_monitor_command(
        supervisor_uuid=payload.supervisor_uuid,
        target_call_uuid=call_uuid,
        mode=payload.mode,
    )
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
