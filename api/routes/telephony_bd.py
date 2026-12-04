"""Tenant-scoped Bangladesh IPTSP SIP Trunks, E.164 DIDs & Voice Presets API."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.voice.bangla_presets import BANGLA_VOICE_PRESETS

router = APIRouter(prefix="/telephony/bd", tags=["telephony-bd"])


class CreateTrunkRequest(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    provider_name: str = Field(min_length=2, max_length=64)
    sip_host: str = Field(min_length=3, max_length=255)
    sip_port: int = Field(default=5060, ge=1, le=65535)
    transport: Literal["udp", "tcp", "tls"] = "udp"
    auth_username: str | None = None
    password: str | None = None
    outbound_clid: str | None = None
    max_channels: int = Field(default=10, ge=1, le=1000)


class TrunkResponse(BaseModel):
    id: int
    organization_id: int
    name: str
    provider_name: str
    sip_host: str
    sip_port: int
    transport: str
    auth_username: str | None = None
    has_password: bool
    outbound_clid_e164: str | None = None
    max_channels: int
    registration_status: str
    is_active: bool
    created_at: datetime


class CreateDIDRequest(BaseModel):
    phone: str
    trunk_id: int | None = None
    route_type: Literal["AI_AGENT", "QUEUE"] = "AI_AGENT"
    route_target_id: str | None = None
    default_language: Literal["bn-BD", "banglish", "en-US"] = "bn-BD"
    recording_enabled: bool = True
    disclosure_text: str | None = None


class DIDResponse(BaseModel):
    id: int
    organization_id: int
    trunk_id: int | None = None
    phone_e164: str
    route_type: str
    route_target_id: str | None = None
    default_language: str
    recording_enabled: bool
    disclosure_text: str | None = None
    created_at: datetime


@router.get("/presets")
async def list_voice_presets(
    _ctx: AuthContext = Depends(
        require_roles(Role.SUPER_ADMIN, Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST)
    ),
):
    return [vars(p) for p in BANGLA_VOICE_PRESETS.values()]


@router.get("/trunks", response_model=list[TrunkResponse])
async def list_trunks(
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN, Role.ORG_ADMIN, Role.SUPERVISOR)),
):
    trunks = await db_client.list_iptsp_trunks(ctx.organization_id)
    return [
        TrunkResponse(
            id=t.id,
            organization_id=t.organization_id,
            name=t.name,
            provider_name=t.provider_name,
            sip_host=t.sip_host,
            sip_port=t.sip_port,
            transport=t.transport,
            auth_username=t.auth_username,
            has_password=bool(t.encrypted_password),
            outbound_clid_e164=t.outbound_clid_e164,
            max_channels=t.max_channels,
            registration_status=t.registration_status,
            is_active=t.is_active,
            created_at=t.created_at,
        )
        for t in trunks
    ]


@router.post("/trunks", response_model=TrunkResponse, status_code=201)
async def create_trunk(
    payload: CreateTrunkRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN, Role.ORG_ADMIN)),
):
    try:
        t = await db_client.create_iptsp_trunk(
            ctx.organization_id,
            name=payload.name,
            provider_name=payload.provider_name,
            sip_host=payload.sip_host,
            sip_port=payload.sip_port,
            transport=payload.transport,
            auth_username=payload.auth_username,
            password=payload.password,
            outbound_clid=payload.outbound_clid,
            max_channels=payload.max_channels,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="telephony.trunk_created",
        resource_type="iptsp_trunk",
        resource_id=str(t.id),
        metadata_json={"provider": t.provider_name, "sip_host": t.sip_host},
        ip_address=ctx.ip_address,
    )
    return TrunkResponse(
        id=t.id,
        organization_id=t.organization_id,
        name=t.name,
        provider_name=t.provider_name,
        sip_host=t.sip_host,
        sip_port=t.sip_port,
        transport=t.transport,
        auth_username=t.auth_username,
        has_password=bool(t.encrypted_password),
        outbound_clid_e164=t.outbound_clid_e164,
        max_channels=t.max_channels,
        registration_status=t.registration_status,
        is_active=t.is_active,
        created_at=t.created_at,
    )


@router.get("/dids", response_model=list[DIDResponse])
async def list_dids(
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN, Role.ORG_ADMIN, Role.SUPERVISOR)),
):
    dids = await db_client.list_tenant_dids(ctx.organization_id)
    return [
        DIDResponse(
            id=d.id,
            organization_id=d.organization_id,
            trunk_id=d.trunk_id,
            phone_e164=d.phone_e164,
            route_type=d.route_type,
            route_target_id=d.route_target_id,
            default_language=d.default_language,
            recording_enabled=d.recording_enabled,
            disclosure_text=d.disclosure_text,
            created_at=d.created_at,
        )
        for d in dids
    ]


@router.post("/dids", response_model=DIDResponse, status_code=201)
async def create_did(
    payload: CreateDIDRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN, Role.ORG_ADMIN)),
):
    try:
        d = await db_client.create_tenant_did(
            ctx.organization_id,
            raw_phone=payload.phone,
            trunk_id=payload.trunk_id,
            route_type=payload.route_type,
            route_target_id=payload.route_target_id,
            default_language=payload.default_language,
            recording_enabled=payload.recording_enabled,
            disclosure_text=payload.disclosure_text,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="telephony.did_created",
        resource_type="tenant_did",
        resource_id=str(d.id),
        metadata_json={"phone_e164": d.phone_e164, "route_type": d.route_type},
        ip_address=ctx.ip_address,
    )
    return DIDResponse(
        id=d.id,
        organization_id=d.organization_id,
        trunk_id=d.trunk_id,
        phone_e164=d.phone_e164,
        route_type=d.route_type,
        route_target_id=d.route_target_id,
        default_language=d.default_language,
        recording_enabled=d.recording_enabled,
        disclosure_text=d.disclosure_text,
        created_at=d.created_at,
    )
