"""Live DB-backed Bangladesh Billing Webhooks & Super Admin Governance API."""

import json
import os

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel

from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.billing.bd_gateways import (
    PLANS,
    compute_bdt_invoice,
    verify_bkash_webhook,
    verify_sslcommerz_signature,
)

router = APIRouter(tags=["billing-superadmin"])


class ImpersonateRequest(BaseModel):
    reason: str


@router.get("/billing/plans")
async def list_plans():
    return [
        {
            **vars(p),
            "invoice_preview": compute_bdt_invoice(p.price_bdt),
        }
        for p in PLANS.values()
    ]


@router.get("/billing/invoices")
async def list_invoices(
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.ANALYST, Role.SUPER_ADMIN)),
):
    rows = await db_client.list_invoices(ctx.organization_id)
    return [
        {
            "id": i.id,
            "invoice_number": i.invoice_number,
            "mushak_bin": i.mushak_bin,
            "subtotal_bdt": i.subtotal_bdt,
            "vat_bdt": i.vat_bdt,
            "total_bdt": i.total_bdt,
            "status": i.status,
            "issued_at": i.issued_at,
        }
        for i in rows
    ]


@router.post("/billing/webhooks/sslcommerz")
async def sslcommerz_ipn_webhook(payload: dict[str, str]):
    store_passwd = os.getenv("SSLCOMMERZ_STORE_PASSWD", "")
    if not verify_sslcommerz_signature(payload, store_passwd):
        raise HTTPException(status_code=401, detail="Invalid SSLCommerz IPN signature")

    org_id_raw = payload.get("value_a")
    plan_code = payload.get("value_b", "starter")
    if org_id_raw and org_id_raw.isdigit() and plan_code in PLANS:
        org_id = int(org_id_raw)
        plan = PLANS[plan_code]
        await db_client.upsert_org_subscription(
            org_id, plan_code=plan_code, status="active", gateway="sslcommerz"
        )
        await db_client.record_payment_and_invoice(
            org_id,
            gateway="sslcommerz",
            external_tx_id=payload.get("tran_id", "tx"),
            subtotal_bdt=plan.price_bdt,
        )

    return {
        "status": "verified",
        "tran_id": payload.get("tran_id"),
        "val_id": payload.get("val_id"),
    }


@router.post("/billing/webhooks/bkash")
async def bkash_tokenized_webhook(
    request: Request,
    x_bkash_signature: str = Header(default="", alias="X-Bkash-Signature"),
):
    raw_body = await request.body()
    app_secret = os.getenv("BKASH_APP_SECRET", "")
    if not verify_bkash_webhook(raw_body, x_bkash_signature, app_secret):
        raise HTTPException(status_code=401, detail="Invalid bKash webhook signature")

    try:
        data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        data = {}
    org_id = data.get("organization_id")
    plan_code = data.get("plan_code", "starter")
    if isinstance(org_id, int) and plan_code in PLANS:
        plan = PLANS[plan_code]
        await db_client.upsert_org_subscription(
            org_id, plan_code=plan_code, status="active", gateway="bkash"
        )
        await db_client.record_payment_and_invoice(
            org_id,
            gateway="bkash",
            external_tx_id=str(data.get("trxID") or data.get("agreementID") or "bkash-tx"),
            subtotal_bdt=plan.price_bdt,
        )
    return {"status": "verified"}


@router.post("/superadmin/organizations/{target_org_id}/suspend")
async def suspend_organization(
    target_org_id: int,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    existing = await db_client.get_org_subscription(target_org_id)
    preserved_plan = existing.plan_code if existing is not None else "starter"
    await db_client.upsert_org_subscription(
        target_org_id, plan_code=preserved_plan, status="suspended"
    )
    await db_client.create_audit_log(
        target_org_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="org.suspended",
        resource_type="organization",
        resource_id=str(target_org_id),
        metadata_json={"suspended_by": ctx.user.email},
        ip_address=ctx.ip_address,
    )
    return {"organization_id": target_org_id, "status": "suspended"}


@router.post("/superadmin/organizations/{target_org_id}/impersonate")
async def impersonate_organization(
    target_org_id: int,
    payload: ImpersonateRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    await db_client.create_audit_log(
        target_org_id,
        actor_user_id=ctx.user.id,
        actor_role=ctx.role.value,
        action="user.impersonated",
        resource_type="organization",
        resource_id=str(target_org_id),
        metadata_json={"reason": payload.reason, "actor_email": ctx.user.email},
        ip_address=ctx.ip_address,
    )
    return {
        "organization_id": target_org_id,
        "impersonated": True,
        "audited": True,
    }


@router.get("/superadmin/health")
async def superadmin_system_health(
    _ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    return {
        "api": "healthy",
        "postgres_pgvector": "configured",
        "redis_arq": "configured",
        "freeswitch_esl": "configured",
        "minio_storage": "configured",
        "mps_disabled": True,
    }
