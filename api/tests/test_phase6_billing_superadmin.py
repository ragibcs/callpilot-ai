"""Phase 6 Gate Tests: BDT/VAT Mushak math, SSLCommerz & bKash webhook verification, quota & Super Admin RBAC/audit."""

import hashlib
import hmac
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.billing_superadmin import router as billing_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.billing.bd_gateways import (
    check_local_quota,
    compute_bdt_invoice,
    sign_sslcommerz_payload,
)


def _app_for(role: Role) -> FastAPI:
    app = FastAPI()
    app.include_router(billing_router, prefix="/api/v1")
    ctx = AuthContext(
        user=SimpleNamespace(id=1, email="sa@callpilot.bd", selected_organization_id=1),
        organization_id=1,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    return app


def test_bdt_vat_mushak_and_local_quota():
    inv = compute_bdt_invoice(14900)
    assert inv["vat_bdt"] == 2235
    assert inv["total_bdt"] == 17135

    ok, _ = check_local_quota(1500, "starter", "active")
    assert ok is True
    blocked, reason = check_local_quota(2000, "starter", "active")
    assert blocked is False and "exhausted" in reason
    susp, _ = check_local_quota(0, "starter", "suspended")
    assert susp is False


def test_sslcommerz_and_bkash_webhook_signature_verification(monkeypatch):
    monkeypatch.setenv("SSLCOMMERZ_STORE_PASSWD", "sandbox_pass_123")
    monkeypatch.setenv("BKASH_APP_KEY", "bk_key")
    monkeypatch.setenv("BKASH_APP_SECRET", "bkash_secret_456")
    monkeypatch.setenv("BKASH_USERNAME", "bk_user")
    monkeypatch.setenv("BKASH_PASSWORD", "bk_pass")

    ssl_tx = SimpleNamespace(
        id=1,
        organization_id=1,
        gateway="sslcommerz",
        external_tx_id="TX-BD-001",
        plan_code="starter",
        currency="BDT",
        amount_bdt=17135,
        status="PENDING",
    )
    bk_tx = SimpleNamespace(
        id=2,
        organization_id=1,
        gateway="bkash",
        external_tx_id="TX-BK-002",
        gateway_payment_id="PAY-BK-2",
        plan_code="starter",
        currency="BDT",
        amount_bdt=17135,
        status="PENDING",
    )

    async def fake_get_tx(*, external_tx_id=None, gateway_payment_id=None):
        if external_tx_id == "TX-BD-001":
            return ssl_tx
        if gateway_payment_id == "PAY-BK-2":
            return bk_tx
        return None

    async def fake_finalize(external_tx_id, **_kwargs):
        tx = ssl_tx if external_tx_id == "TX-BD-001" else bk_tx
        tx.status = "VERIFIED"
        return tx, SimpleNamespace(id=tx.id), False

    mock_db = SimpleNamespace(
        get_payment_tx_by_gateway_or_external_id=AsyncMock(side_effect=fake_get_tx),
        finalize_verified_payment_tx=AsyncMock(side_effect=fake_finalize),
    )

    client = TestClient(_app_for(Role.ORG_ADMIN))

    payload = {
        "tran_id": "TX-BD-001",
        "val_id": "VAL-999",
        "amount": "17135.00",
        "verify_key": "amount,tran_id,val_id",
    }
    payload["verify_sign"] = sign_sslcommerz_payload(payload, "sandbox_pass_123")

    with patch("api.routes.billing_superadmin.db_client", mock_db):
        assert client.post("/api/v1/billing/webhooks/sslcommerz", json=payload).status_code == 200

        tampered = {**payload, "amount": "1.00"}
        assert client.post("/api/v1/billing/webhooks/sslcommerz", json=tampered).status_code == 401

        assert (
            client.post(
                "/api/v1/billing/webhooks/bkash",
                json={"paymentID": "UNKNOWN-PAY"},
            ).status_code
            == 404
        )

        async def fake_post(self, url, **_kwargs):
            resp = SimpleNamespace()
            if url.endswith("/token/grant"):
                resp.json = lambda: {"id_token": "tok-1"}
            elif url.endswith("/checkout/execute"):
                resp.json = lambda: {
                    "transactionStatus": "Completed",
                    "trxID": "TRX-002",
                    "amount": "17135",
                    "currency": "BDT",
                    "merchantInvoiceNumber": "TX-BK-002",
                }
            return resp

        with patch("httpx.AsyncClient.post", new=fake_post):
            assert (
                client.post(
                    "/api/v1/billing/webhooks/bkash",
                    json={"paymentID": "PAY-BK-2"},
                ).status_code
                == 200
            )


def test_superadmin_suspend_and_audited_impersonation_rbac():
    # ORG_ADMIN must be rejected with 403
    org_client = TestClient(_app_for(Role.ORG_ADMIN))
    assert org_client.post("/api/v1/superadmin/organizations/2/suspend").status_code == 403
    assert org_client.get("/api/v1/superadmin/health").status_code == 403

    # SUPER_ADMIN succeeds and writes immutable audit logs
    sa_client = TestClient(_app_for(Role.SUPER_ADMIN))
    mock_db = SimpleNamespace(
        get_org_subscription=AsyncMock(
            return_value=SimpleNamespace(plan_code="enterprise", status="active")
        ),
        upsert_org_subscription=AsyncMock(),
        create_audit_log=AsyncMock(),
    )
    with patch("api.routes.billing_superadmin.db_client", mock_db):
        assert sa_client.post("/api/v1/superadmin/organizations/2/suspend").status_code == 200
        assert (
            sa_client.post(
                "/api/v1/superadmin/organizations/2/impersonate",
                json={"reason": "Investigating IPTSP SIP registration"},
            ).status_code
            == 200
        )
        mock_db.upsert_org_subscription.assert_awaited_once()
        assert mock_db.create_audit_log.await_count == 2
