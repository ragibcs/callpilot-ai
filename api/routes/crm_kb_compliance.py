"""Live DB-backed CRM, Local Knowledge Base (PDF/DOCX/TXT + FAQs), DND/PDPA Compliance & Campaign Pre-Flight API."""

import os
import tempfile
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.compliance.dial_guard import preflight_campaign_contacts
from api.services.crm.memory import build_caller_memory
from api.services.kb.faq_suggest import mine_faq_suggestions
from api.services.kb.local_parser import chunk_text, extract_text_from_file
from api.utils.phone import normalize_phone_e164

router = APIRouter(tags=["crm-kb-compliance"])


class CustomerUpsertRequest(BaseModel):
    phone: str
    name: str | None = None
    email: str | None = None
    language_pref: str = "bn-BD"
    tags: list[str] = Field(default_factory=list)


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
    use_db_compliance: bool = True


class TicketCreateRequest(BaseModel):
    customer_phone: str
    customer_name: str | None = None
    call_uuid: str | None = None
    subject: str = Field(min_length=2, max_length=255)
    description: str | None = None
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"] = "MEDIUM"


class FAQCreateRequest(BaseModel):
    question: str = Field(min_length=3)
    answer: str = Field(min_length=1)
    language: str = "bn-BD"
    category: str | None = None


class FAQSuggestRequest(BaseModel):
    unresolved_questions: list[str]


@router.get("/crm/customers")
async def list_customers(
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    rows = await db_client.list_customers(ctx.organization_id, search=search, limit=limit)
    return [
        {
            "id": c.id,
            "organization_id": c.organization_id,
            "phone_e164": c.phone_e164,
            "name": c.name,
            "email": c.email,
            "language_pref": c.language_pref,
            "tags": c.tags or [],
            "created_at": c.created_at,
        }
        for c in rows
    ]


@router.post("/crm/customers", status_code=201)
async def upsert_customer(
    payload: CustomerUpsertRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        c = await db_client.upsert_customer(
            ctx.organization_id,
            raw_phone=payload.phone,
            name=payload.name,
            email=payload.email,
            language_pref=payload.language_pref,
            tags=payload.tags,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "id": c.id,
        "organization_id": c.organization_id,
        "phone_e164": c.phone_e164,
        "name": c.name,
        "email": c.email,
        "language_pref": c.language_pref,
        "tags": c.tags or [],
    }


@router.get("/crm/tickets")
async def list_tickets(
    customer_id: int | None = Query(default=None),
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    rows = await db_client.list_tickets(ctx.organization_id, customer_id=customer_id)
    return [
        {
            "id": t.id,
            "organization_id": t.organization_id,
            "customer_id": t.customer_id,
            "call_uuid": t.call_uuid,
            "subject": t.subject,
            "status": t.status,
            "priority": t.priority,
            "created_at": t.created_at,
        }
        for t in rows
    ]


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

    customer = await db_client.upsert_customer(
        ctx.organization_id,
        raw_phone=phone_e164,
        name=payload.customer_name,
    )
    ticket = await db_client.create_ticket(
        ctx.organization_id,
        customer_id=customer.id,
        subject=payload.subject,
        description=payload.description,
        call_uuid=payload.call_uuid,
        priority=payload.priority,
        assigned_to_user_id=ctx.user.id,
    )
    memory = build_caller_memory(
        phone_e164=phone_e164,
        customer={"name": customer.name, "language_pref": customer.language_pref},
        open_tickets=[{"subject": ticket.subject}],
    )
    return {
        "id": ticket.id,
        "organization_id": ctx.organization_id,
        "customer_id": customer.id,
        "customer_phone_e164": phone_e164,
        "call_uuid": ticket.call_uuid,
        "subject": ticket.subject,
        "priority": ticket.priority,
        "status": ticket.status,
        "caller_memory_preview": memory.prompt_snippet,
    }


@router.get("/knowledge-base/faqs")
async def list_faqs(
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    rows = await db_client.list_faqs(ctx.organization_id)
    return [
        {
            "id": f.id,
            "question": f.question,
            "answer": f.answer,
            "language": f.language,
            "category": f.category,
            "status": f.status,
        }
        for f in rows
    ]


@router.post("/knowledge-base/faqs", status_code=201)
async def create_faq(
    payload: FAQCreateRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    faq = await db_client.create_faq(
        ctx.organization_id,
        question=payload.question,
        answer=payload.answer,
        language=payload.language,
        category=payload.category,
    )
    return {
        "id": faq.id,
        "organization_id": faq.organization_id,
        "question": faq.question,
        "answer": faq.answer,
        "language": faq.language,
        "category": faq.category,
    }


@router.post("/knowledge-base/local-upload")
async def local_kb_upload(
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(require_roles(Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    """Parse and chunk PDF/DOCX/TXT locally without external MPS."""
    suffix = os.path.splitext(file.filename or "upload.txt")[1] or ".txt"
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name
        text = extract_text_from_file(tmp_path)
        chunks = chunk_text(text)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return {
        "organization_id": ctx.organization_id,
        "filename": file.filename,
        "chunk_count": len(chunks),
        "preview": chunks[0].content[:200] if chunks else "",
    }


@router.post("/knowledge-base/faq-suggestions")
async def suggest_faqs(
    payload: FAQSuggestRequest,
    _ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.ANALYST, Role.SUPER_ADMIN)
    ),
):
    return [vars(s) for s in mine_faq_suggestions(payload.unresolved_questions)]


@router.post("/compliance/dnc", status_code=201)
async def add_dnd_number(
    payload: DNDEntryRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        row = await db_client.upsert_dnc_number(
            ctx.organization_id,
            raw_phone=payload.phone,
            source=payload.source,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await db_client.create_audit_log(
        ctx.organization_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="dnd.added",
        resource_type="dnc_number",
        resource_id=row.phone_e164,
        metadata_json={"source": row.source, "reason": row.reason},
        ip_address=ctx.ip_address,
    )
    return {
        "id": row.id,
        "organization_id": row.organization_id,
        "phone_e164": row.phone_e164,
        "source": row.source,
        "reason": row.reason,
    }


@router.post("/compliance/consents", status_code=201)
async def record_consent(
    payload: ConsentRequest,
    ctx: AuthContext = Depends(
        require_roles(Role.AGENT, Role.SUPERVISOR, Role.ORG_ADMIN, Role.SUPER_ADMIN)
    ),
):
    try:
        row = await db_client.record_customer_consent(
            ctx.organization_id,
            raw_phone=payload.phone,
            channel=payload.channel,
            purpose=payload.purpose,
            consent_given=payload.consent_given,
            proof_ref=payload.proof_ref,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "id": row.id,
        "organization_id": row.organization_id,
        "phone_e164": row.phone_e164,
        "channel": row.channel,
        "purpose": row.purpose,
        "consent_given": row.consent_given,
        "proof_ref": row.proof_ref,
    }


@router.post("/campaigns/preflight")
async def campaign_preflight(
    payload: CampaignPreflightRequest,
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.SUPERVISOR, Role.SUPER_ADMIN)),
):
    dnd_set = {normalize_phone_e164(p) for p in payload.dnd_phones}
    consented_set = {normalize_phone_e164(p) for p in payload.consented_phones}
    if payload.use_db_compliance:
        dnd_set |= await db_client.get_active_dnd_set(ctx.organization_id)
        consented_set |= await db_client.get_consented_phone_set(ctx.organization_id)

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
