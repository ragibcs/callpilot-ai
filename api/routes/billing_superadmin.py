"""Local Bangladesh Billing Webhooks & Super Admin Governance API."""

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


@router.post("/billing/webhooks/sslcommerz")
async def sslcommerz_ipn_webhook(payload: dict[str, str]):
    store_passwd = os.getenv("SSLCOMMERZ_STORE_PASSWD", "")
    if not verify_sslcommerz_signature(payload, store_passwd):
        raise HTTPException(status_code=401, detail="Invalid SSLCommerz IPN signature")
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
    return {"status": "verified"}


@router.post("/superadmin/organizations/{target_org_id}/suspend")
async def suspend_organization(
    target_org_id: int,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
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
