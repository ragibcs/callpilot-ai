"""Live DB-backed Bangladesh Billing Webhooks, Checkout, Usage & Super Admin Governance API."""

import asyncio
from datetime import UTC, datetime, timedelta
import json
import os
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
import httpx
import jwt
from pydantic import BaseModel

from api.constants import (
    BACKEND_API_ENDPOINT,
    ENVIRONMENT,
    MINIO_ENDPOINT,
    OSS_JWT_SECRET,
    REDIS_URL,
    UI_APP_URL,
)
from api.db import db_client
from api.services.auth.rbac import AuthContext, Role, require_roles
from api.services.billing.bd_gateways import (
    PLANS,
    compute_bdt_invoice,
    verify_sslcommerz_signature,
)

router = APIRouter(tags=["billing-superadmin"])


class ImpersonateRequest(BaseModel):
    reason: str


class CheckoutRequest(BaseModel):
    gateway: str = "sslcommerz"
    plan_code: str = "starter"


async def _load_plans() -> list:
    try:
        rows = await db_client.list_subscription_plans()
        if rows:
            return rows
    except Exception:
        pass
    return list(PLANS.values())


async def _resolve_plan(plan_code: str):
    code = plan_code.lower()
    try:
        row = await db_client.get_subscription_plan(code)
        if row is not None:
            return row
        # Confirm subscription_plans catalog exists before failing closed on unknown code
        if await db_client.list_subscription_plans(active_only=False):
            return None
    except Exception:
        pass
    return PLANS.get(code)


@router.get("/billing/plans")
async def list_plans():
    plans = await _load_plans()
    return [
        {
            "code": p.code,
            "name": p.name,
            "price_bdt": p.price_bdt,
            "price_usd": p.price_usd,
            "included_minutes": p.included_minutes,
            "max_seats": p.max_seats,
            "max_concurrency": p.max_concurrency,
            "invoice_preview": compute_bdt_invoice(p.price_bdt),
        }
        for p in plans
    ]


@router.get("/billing/usage")
async def get_billing_usage(
    ctx: AuthContext = Depends(
        require_roles(Role.ORG_ADMIN, Role.ANALYST, Role.SUPERVISOR, Role.SUPER_ADMIN)
    ),
):
    sub = await db_client.get_org_subscription(ctx.organization_id)
    plan_code = sub.plan_code if sub else "starter"
    plan = await _resolve_plan(plan_code) or PLANS["starter"]
    members = await db_client.list_organization_members(ctx.organization_id)
    return {
        "organization_id": ctx.organization_id,
        "plan_code": plan.code,
        "plan_name": plan.name,
        "status": sub.status if sub else "active",
        "monthly_bdt": plan.price_bdt,
        "monthly_usd": plan.price_usd,
        "minutes_used": int(sub.minutes_used if sub else 0),
        "included_minutes": plan.included_minutes,
        "minutes_limit": plan.included_minutes,
        "seats_used": len(members),
        "seats_limit": plan.max_seats,
        "max_concurrency": plan.max_concurrency,
        "gateway": sub.gateway if sub else None,
    }


@router.post("/billing/checkout")
async def initiate_billing_checkout(
    payload: CheckoutRequest,
    ctx: AuthContext = Depends(require_roles(Role.ORG_ADMIN, Role.SUPER_ADMIN)),
):
    plan_code = payload.plan_code.lower()
    plan = await _resolve_plan(plan_code)
    if plan is None:
        raise HTTPException(status_code=422, detail=f"Unknown plan_code: {payload.plan_code}")
    inv = compute_bdt_invoice(plan.price_bdt)
    tran_id = f"CP-{ctx.organization_id}-{uuid.uuid4().hex[:10].upper()}"
    gw = payload.gateway.lower()

    if gw in {"sslcommerz", "card"}:
        store_id = os.getenv("SSLCOMMERZ_STORE_ID", "")
        store_passwd = os.getenv("SSLCOMMERZ_STORE_PASSWD", "")
        sandbox = os.getenv("SSLCOMMERZ_SANDBOX", "true").lower() == "true"
        api_url = (
            "https://sandbox.sslcommerz.com/gwprocess/v4/api.php"
            if sandbox
            else "https://securepay.sslcommerz.com/gwprocess/v4/api.php"
        )
        if store_id and store_passwd:
            form_data = {
                "store_id": store_id,
                "store_passwd": store_passwd,
                "total_amount": str(inv["total_bdt"]),
                "currency": "BDT",
                "tran_id": tran_id,
                "success_url": f"{UI_APP_URL.rstrip('/')}/settings/billing?status=success&tran_id={tran_id}",
                "fail_url": f"{UI_APP_URL.rstrip('/')}/settings/billing?status=failed&tran_id={tran_id}",
                "cancel_url": f"{UI_APP_URL.rstrip('/')}/settings/billing?status=cancelled&tran_id={tran_id}",
                "ipn_url": f"{BACKEND_API_ENDPOINT.rstrip('/')}/api/v1/billing/webhooks/sslcommerz",
                "product_name": f"CallPilot AI {plan.name}",
                "product_category": "SaaS",
                "product_profile": "non-physical-goods",
                "cus_name": ctx.user.email or "Customer",
                "cus_email": ctx.user.email or "billing@callpilot.ai",
                "cus_add1": "Dhaka",
                "cus_city": "Dhaka",
                "cus_country": "Bangladesh",
                "cus_phone": "+8801700000000",
                "shipping_method": "NO",
                "value_a": str(ctx.organization_id),
                "value_b": plan.code,
            }
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(api_url, data=form_data)
                data = resp.json()
            gateway_url = data.get("GatewayPageURL")
            if not gateway_url:
                raise HTTPException(
                    status_code=502,
                    detail=data.get("failedreason") or "SSLCommerz session initiation failed",
                )
            await db_client.create_pending_payment_tx(
                ctx.organization_id,
                gateway="sslcommerz",
                external_tx_id=tran_id,
                plan_code=plan.code,
                subtotal_bdt=plan.price_bdt,
            )
            return {
                "gateway": "sslcommerz",
                "tran_id": tran_id,
                "checkout_url": gateway_url,
                "amount_bdt": inv["total_bdt"],
            }
        await db_client.create_pending_payment_tx(
            ctx.organization_id,
            gateway="sslcommerz",
            external_tx_id=tran_id,
            plan_code=plan.code,
            subtotal_bdt=plan.price_bdt,
        )
        return {
            "gateway": "sslcommerz",
            "tran_id": tran_id,
            "checkout_url": None,
            "amount_bdt": inv["total_bdt"],
            "message": "Configure SSLCOMMERZ_STORE_ID and SSLCOMMERZ_STORE_PASSWD in Environment (.env) to open live SSLCommerz checkout.",
        }

    if gw == "bkash":
        app_key = os.getenv("BKASH_APP_KEY", "")
        app_secret = os.getenv("BKASH_APP_SECRET", "")
        username = os.getenv("BKASH_USERNAME", "")
        password = os.getenv("BKASH_PASSWORD", "")
        sandbox = os.getenv("BKASH_SANDBOX", "true").lower() == "true"
        base_url = (
            "https://tokenized.sandbox.bka.sh/v1.2.0-beta"
            if sandbox
            else "https://tokenized.pay.bka.sh/v1.2.0-beta"
        )
        if app_key and app_secret and username and password:
            async with httpx.AsyncClient(timeout=15.0) as client:
                tok_resp = await client.post(
                    f"{base_url}/tokenized/checkout/token/grant",
                    headers={"username": username, "password": password},
                    json={"app_key": app_key, "app_secret": app_secret},
                )
                id_token = tok_resp.json().get("id_token")
                if not id_token:
                    raise HTTPException(status_code=502, detail="bKash token grant failed")
                create_resp = await client.post(
                    f"{base_url}/tokenized/checkout/create",
                    headers={"Authorization": id_token, "X-APP-Key": app_key},
                    json={
                        "mode": "0011",
                        "payerReference": str(ctx.organization_id),
                        "callbackURL": f"{BACKEND_API_ENDPOINT.rstrip('/')}/api/v1/billing/bkash/callback",
                        "amount": str(inv["total_bdt"]),
                        "currency": "BDT",
                        "intent": "sale",
                        "merchantInvoiceNumber": tran_id,
                    },
                )
                cdata = create_resp.json()
            bkash_url = cdata.get("bkashURL")
            payment_id = cdata.get("paymentID")
            if not bkash_url or not payment_id:
                raise HTTPException(
                    status_code=502,
                    detail=cdata.get("statusMessage") or "bKash checkout creation failed",
                )
            await db_client.create_pending_payment_tx(
                ctx.organization_id,
                gateway="bkash",
                external_tx_id=tran_id,
                gateway_payment_id=str(payment_id),
                plan_code=plan.code,
                subtotal_bdt=plan.price_bdt,
            )
            return {
                "gateway": "bkash",
                "tran_id": tran_id,
                "payment_id": str(payment_id),
                "checkout_url": bkash_url,
                "amount_bdt": inv["total_bdt"],
            }
        return {
            "gateway": "bkash",
            "tran_id": tran_id,
            "checkout_url": None,
            "amount_bdt": inv["total_bdt"],
            "message": "Configure BKASH_APP_KEY, BKASH_APP_SECRET, BKASH_USERNAME, BKASH_PASSWORD in Environment (.env) to open live bKash checkout.",
        }

    raise HTTPException(status_code=422, detail=f"Unsupported gateway: {payload.gateway}")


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
            "amount_bdt": i.total_bdt,
            "status": i.status,
            "issued_at": i.issued_at,
            "issued_date": i.issued_at.strftime("%d %b %Y") if i.issued_at else None,
        }
        for i in rows
    ]


@router.post("/billing/webhooks/sslcommerz")
async def sslcommerz_ipn_webhook(request: Request):
    """Accept SSLCommerz IPN (form or JSON), verify signature + Validation API + server-side pending TX."""
    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        raw_payload = await request.json()
        payload = {str(k): str(v) for k, v in raw_payload.items()}
    else:
        form = await request.form()
        payload = {str(k): str(v) for k, v in form.items()}

    store_passwd = os.getenv("SSLCOMMERZ_STORE_PASSWD", "")
    if not verify_sslcommerz_signature(payload, store_passwd):
        raise HTTPException(status_code=401, detail="Invalid SSLCommerz IPN signature")

    tran_id = payload.get("tran_id", "").strip()
    if not tran_id:
        raise HTTPException(status_code=422, detail="tran_id is required")

    tx = await db_client.get_payment_tx_by_gateway_or_external_id(external_tx_id=tran_id)
    if tx is None or tx.gateway != "sslcommerz":
        raise HTTPException(status_code=404, detail=f"Unknown SSLCommerz transaction: {tran_id}")

    val_id = payload.get("val_id")
    if tx.status == "VERIFIED":
        _, _, replay = await db_client.finalize_verified_payment_tx(
            tx.external_tx_id,
            expected_gateway="sslcommerz",
            paid_amount_bdt=int(tx.amount_bdt),
            currency=tx.currency,
            gateway_payment_id=val_id,
        )
        return {
            "status": "verified",
            "tran_id": tx.external_tx_id,
            "val_id": val_id,
            "idempotent_replay": replay,
        }

    store_id = os.getenv("SSLCOMMERZ_STORE_ID", "")
    require_validation = ENVIRONMENT != "test" or (
        os.getenv("SSLCOMMERZ_VERIFY_ORDER_API", "false").lower() == "true"
    )
    if require_validation:
        if not (store_id and store_passwd and val_id):
            raise HTTPException(
                status_code=503,
                detail="SSLCommerz order validation API requires SSLCOMMERZ_STORE_ID, SSLCOMMERZ_STORE_PASSWD, and val_id",
            )
        sandbox = os.getenv("SSLCOMMERZ_SANDBOX", "true").lower() == "true"
        val_url = (
            "https://sandbox.sslcommerz.com/validator/api/validationserverAPI.php"
            if sandbox
            else "https://securepay.sslcommerz.com/validator/api/validationserverAPI.php"
        )
        async with httpx.AsyncClient(timeout=10.0) as client:
            vresp = await client.get(
                val_url,
                params={"val_id": val_id, "store_id": store_id, "store_passwd": store_passwd, "format": "json"},
            )
            vdata = vresp.json()
        if vdata.get("status") not in {"VALID", "VALIDATED"}:
            raise HTTPException(status_code=400, detail="SSLCommerz order validation failed")
        if vdata.get("tran_id") and vdata.get("tran_id") != tx.external_tx_id:
            raise HTTPException(status_code=400, detail="SSLCommerz tran_id mismatch")
        raw_amount = vdata.get("amount", payload.get("amount", tx.amount_bdt))
        currency = str(vdata.get("currency_type") or vdata.get("currency") or "BDT")
    else:
        raw_amount = payload.get("amount", tx.amount_bdt)
        currency = str(payload.get("currency_type") or payload.get("currency") or "BDT")

    try:
        paid_amount_bdt = round(float(raw_amount))
        _, _, replay = await db_client.finalize_verified_payment_tx(
            tx.external_tx_id,
            expected_gateway="sslcommerz",
            paid_amount_bdt=paid_amount_bdt,
            currency=currency,
            gateway_payment_id=val_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": "verified",
        "tran_id": tx.external_tx_id,
        "val_id": val_id,
        "idempotent_replay": replay,
    }


async def _verify_and_finalize_bkash_payment(payment_id: str, callback_status: str | None = None) -> dict:
    """Verify a bKash Tokenized Checkout payment server-side via Execute + Query API against a pending TX."""
    pid = payment_id.strip()
    if not pid:
        raise HTTPException(status_code=422, detail="paymentID is required")

    tx = await db_client.get_payment_tx_by_gateway_or_external_id(
        gateway_payment_id=pid,
        external_tx_id=pid,
    )
    if tx is None or tx.gateway != "bkash":
        raise HTTPException(status_code=404, detail=f"Unknown bKash paymentID: {pid}")

    if callback_status and callback_status.lower() in {"cancel", "cancelled", "failure", "failed"}:
        await db_client.mark_payment_tx_failed(
            tx.organization_id, tx.external_tx_id, status=callback_status.upper()
        )
        raise HTTPException(status_code=400, detail=f"bKash payment {callback_status.lower()}")

    if tx.status == "VERIFIED":
        return {
            "status": "verified",
            "tran_id": tx.external_tx_id,
            "payment_id": pid,
            "idempotent_replay": True,
        }

    app_key = os.getenv("BKASH_APP_KEY", "")
    app_secret = os.getenv("BKASH_APP_SECRET", "")
    username = os.getenv("BKASH_USERNAME", "")
    password = os.getenv("BKASH_PASSWORD", "")
    if not (app_key and app_secret and username and password):
        raise HTTPException(
            status_code=503,
            detail="bKash server credentials are not configured",
        )

    sandbox = os.getenv("BKASH_SANDBOX", "true").lower() == "true"
    base_url = (
        "https://tokenized.sandbox.bka.sh/v1.2.0-beta"
        if sandbox
        else "https://tokenized.pay.bka.sh/v1.2.0-beta"
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        tok_resp = await client.post(
            f"{base_url}/tokenized/checkout/token/grant",
            headers={"username": username, "password": password},
            json={"app_key": app_key, "app_secret": app_secret},
        )
        id_token = tok_resp.json().get("id_token")
        if not id_token:
            raise HTTPException(status_code=502, detail="bKash token grant failed")

        exec_resp = await client.post(
            f"{base_url}/tokenized/checkout/execute",
            headers={"Authorization": id_token, "X-APP-Key": app_key},
            json={"paymentID": pid},
        )
        pdata = exec_resp.json()
        if pdata.get("transactionStatus") != "Completed":
            query_resp = await client.post(
                f"{base_url}/tokenized/checkout/payment/status",
                headers={"Authorization": id_token, "X-APP-Key": app_key},
                json={"paymentID": pid},
            )
            pdata = query_resp.json()

    if pdata.get("transactionStatus") != "Completed":
        raise HTTPException(
            status_code=400,
            detail=pdata.get("statusMessage") or "bKash payment not completed",
        )
    trx_id = str(pdata.get("trxID") or "").strip()
    if not trx_id:
        raise HTTPException(status_code=400, detail="bKash verification missing trxID")
    merchant_inv = pdata.get("merchantInvoiceNumber")
    if merchant_inv and str(merchant_inv) != tx.external_tx_id:
        raise HTTPException(status_code=400, detail="bKash merchantInvoiceNumber mismatch")

    try:
        paid_amount_bdt = round(float(pdata.get("amount", 0)))
        currency = str(pdata.get("currency") or "")
        _, _, replay = await db_client.finalize_verified_payment_tx(
            tx.external_tx_id,
            expected_gateway="bkash",
            paid_amount_bdt=paid_amount_bdt,
            currency=currency,
            gateway_payment_id=trx_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": "verified",
        "tran_id": tx.external_tx_id,
        "payment_id": pid,
        "trx_id": trx_id,
        "idempotent_replay": replay,
    }


@router.get("/billing/bkash/callback")
async def bkash_tokenized_callback(
    payment_id: str = Query(..., alias="paymentID"),
    status: str | None = Query(default=None),
):
    return await _verify_and_finalize_bkash_payment(payment_id, status)


@router.post("/billing/webhooks/bkash")
async def bkash_tokenized_webhook(request: Request):
    """Server-verified bKash Tokenized Checkout webhook/callback (Execute + Query API, never client body claims)."""
    try:
        data = await request.json()
    except Exception:
        data = {}
    payment_id = str(data.get("paymentID") or data.get("payment_id") or "")
    callback_status = data.get("status")
    return await _verify_and_finalize_bkash_payment(payment_id, callback_status)


@router.get("/superadmin/tenants")
async def list_superadmin_tenants(
    _ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    return await db_client.list_all_tenants_summary()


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
        metadata_json={"suspended_by": ctx.user.email, "preserved_plan": preserved_plan},
        ip_address=ctx.ip_address,
    )
    return {"organization_id": target_org_id, "plan_code": preserved_plan, "status": "suspended"}


@router.post("/superadmin/organizations/{target_org_id}/impersonate")
async def impersonate_organization(
    target_org_id: int,
    payload: ImpersonateRequest,
    ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    ttl_seconds = 900
    now = datetime.now(UTC)
    token_payload = {
        "sub": str(ctx.user.id),
        "email": ctx.user.email,
        "organization_id": target_org_id,
        "impersonated_by": ctx.user.id,
        "impersonated_by_email": ctx.user.email,
        "reason": payload.reason,
        "iat": now,
        "exp": now + timedelta(seconds=ttl_seconds),
    }
    token = jwt.encode(token_payload, OSS_JWT_SECRET, algorithm="HS256")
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
        "token": token,
        "expires_in_seconds": ttl_seconds,
        "impersonated": True,
        "audited": True,
    }


async def _tcp_probe(host: str, port: int, timeout: float = 2.0) -> dict:
    t0 = time.perf_counter()
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port), timeout=timeout
        )
        writer.close()
        await writer.wait_closed()
        return {"status": "healthy", "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
    except Exception as exc:
        return {"status": "unreachable", "error": str(exc)}


@router.get("/superadmin/health")
async def superadmin_system_health(
    _ctx: AuthContext = Depends(require_roles(Role.SUPER_ADMIN)),
):
    # 1. Postgres live probe
    pg_probe = {"status": "unreachable"}
    t0 = time.perf_counter()
    try:
        await asyncio.wait_for(db_client.execute_raw_query("SELECT 1"), timeout=2.0)
        pg_probe = {"status": "healthy", "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}
    except Exception as exc:
        pg_probe = {"status": "unreachable", "error": str(exc)}

    # 2. Redis live probe
    redis_probe = {"status": "unreachable"}
    t1 = time.perf_counter()
    try:
        import redis.asyncio as aioredis

        rc = aioredis.from_url(REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        pong = await asyncio.wait_for(rc.ping(), timeout=2.0)
        await rc.aclose()
        redis_probe = {
            "status": "healthy" if pong else "degraded",
            "latency_ms": round((time.perf_counter() - t1) * 1000, 1),
        }
    except Exception as exc:
        redis_probe = {"status": "unreachable", "error": str(exc)}

    # 3. MinIO TCP probe
    minio_host_port = MINIO_ENDPOINT.replace("http://", "").replace("https://", "").split("/")[0]
    if ":" in minio_host_port:
        m_host, m_port_str = minio_host_port.rsplit(":", 1)
        m_port = int(m_port_str)
    else:
        m_host, m_port = minio_host_port, 9000
    minio_probe = await _tcp_probe(m_host, m_port)

    # 4. FreeSWITCH ESL TCP probe
    fs_host = os.getenv("FREESWITCH_ESL_HOST", "freeswitch")
    fs_port = int(os.getenv("FREESWITCH_ESL_PORT", "8021"))
    fs_probe = await _tcp_probe(fs_host, fs_port)

    return {
        "api": "healthy",
        "fastapi": "OK",
        "postgres": "OK" if pg_probe["status"] == "healthy" else "ERROR",
        "postgres_pgvector": pg_probe["status"],
        "redis_arq": redis_probe["status"],
        "freeswitch_esl": fs_probe["status"],
        "minio_storage": minio_probe["status"],
        "probes": {
            "postgres": pg_probe,
            "redis": redis_probe,
            "minio": minio_probe,
            "freeswitch_esl": fs_probe,
        },
        "mps_disabled": True,
    }
