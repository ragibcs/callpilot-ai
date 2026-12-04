"""CRM, Knowledge Base FAQs, Compliance (DND & PDPA Consents), and Campaign Pre-Flight API."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.compliance.dial_guard import preflight_campaign_contacts
from api.services.crm.memory import build_caller_memory
from api.services.kb.faq_suggest import mine_faq_suggestions
from api.utils.phone import normalize_phone_e164

router = APIRouter(tags=["crm-kb-compliance"])


class DNDEntryRequest(BaseModel):
    phone: str
    source: str = "MANUAL"
    reason: str | None = None


class ConsentRequest(BaseModel):
    phone: str
    channel: Literal["VOICE", "SMS"] = "VOICE"
    purpose: str = "OUTBOUND_CAMPAIGN"
    consent_given: bool = True
    proof_ref: str | None = None


class CampaignPreflightRequest(BaseModel):
    phones: list[str]
    dnd_phones: list[str] = Field(default_factory=list)
    consented_phones: list[str] = Field(default_factory=list)


class TicketCreateRequest(BaseModel):
    customer_phone: str
    call_uuid: str | None = None
    subject: str = Field(min_length=2, max_length=255)
    description: str | None = None
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] = "MEDIUM"


class FAQSuggestRequest(BaseModel):
    unresolved_questions: list[str]


@router.post("/compliance/dnc", status_code=201)
async def add_dnd_number(
    payload: DNDEntryRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        phone_e164 = normalize_phone_e164(payload.phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="dnd.added",
        resource_type="dnc_number",
        resource_id=phone_e164,
        metadata_json={"source": payload.source, "reason": payload.reason},
        ip_address=ctx.ip_address,
    )
    return {
        "organization_id": ctx.organization_id,
        "phone_e164": phone_e164,
        "source": payload.source,
        "reason": payload.reason,
    }


@router.post("/compliance/consents", status_code=201)
async def record_consent(
    payload: ConsentRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        phone_e164 = normalize_phone_e164(payload.phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "organization_id": ctx.organization_id,
        "phone_e164": phone_e164,
        "channel": payload.channel,
        "purpose": payload.purpose,
        "consent_given": payload.consent_given,
        "proof_ref": payload.proof_ref,
    }


@router.post("/campaigns/preflight")
async def campaign_preflight(
    payload: CampaignPreflightRequest,
    _ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.SUPER_ADMIN)),
):
    dnd_set = {normalize_phone_e164(p) for p in payload.dnd_phones}
    consented_set = {normalize_phone_e164(p) for p in payload.consented_phones}
    report = preflight_campaign_contacts(
        payload.phones, dnd_set=dnd_set, consented_set=consented_set
    )
    return {
        "total_rows": report.total_rows,
        "eligible_count": len(report.eligible_phones),
        "invalid_count": report.invalid_count,
        "dnd_excluded_count": report.dnd_excluded_count,
        "missing_consent_count": report.missing_consent_count,
        "outside_hours": report.outside_hours,
    }


@router.post("/crm/tickets", status_code=201)
async def create_ticket(
    payload: TicketCreateRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        phone_e164 = normalize_phone_e164(payload.customer_phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    memory = build_caller_memory(
        phone_e164=phone_e164,
        customer={"name": None, "language_pref": "bn-BD"},
        open_tickets=[{"subject": payload.subject}],
    )
    return {
        "organization_id": ctx.organization_id,
        "customer_phone_e164": phone_e164,
        "call_uuid": payload.call_uuid,
        "subject": payload.subject,
        "priority": payload.priority,
        "status": "OPEN",
        "caller_memory_preview": memory.prompt_snippet,
    }


@router.post("/knowledge-base/faq-suggestions")
async def suggest_faqs(
    payload: FAQSuggestRequest,
    _ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    return [vars(s) for s in mine_faq_suggestions(payload.unresolved_questions)]
