"""H4 Hardening Tests: bKash Execute/Query & SSLCommerz Pending-TX Verification, DB subscription_plans, and MPS Removal."""

import os
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from api.constants import ENABLE_MPS, MPS_API_URL
from api.db.db_client import DBClient
from api.db.models import OrganizationModel
from api.routes.billing_superadmin import router as billing_router
from api.routes.organization_usage import router as org_usage_router
from api.services.auth.depends import get_user, get_user_with_selected_organization
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.billing.bd_gateways import compute_bdt_invoice, sign_sslcommerz_payload


def _make_billing_app(org_id: int = 10, role: Role = Role.ORG_ADMIN) -> FastAPI:
    app = FastAPI()
    app.include_router(billing_router, prefix="/api/v1")
    app.include_router(org_usage_router, prefix="/api/v1")
    user = SimpleNamespace(id=1, email="admin@org10.bd", selected_organization_id=org_id, provider_id="p1")
    ctx = AuthContext(
        user=user,
        organization_id=org_id,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    app.dependency_overrides[get_user] = lambda: user
    app.dependency_overrides[get_user_with_selected_organization] = lambda: user
    return app


def test_1_bkash_checkout_execute_query_and_anti_spoofing(monkeypatch):
    """Verify bKash checkout creates pending TX, callback verifies via Execute+Query API, ignores body claims, and is idempotent."""
    monkeypatch.setenv("BKASH_APP_KEY", "bk_key")
    monkeypatch.setenv("BKASH_APP_SECRET", "bk_secret")
    monkeypatch.setenv("BKASH_USERNAME", "bk_user")
    monkeypatch.setenv("BKASH_PASSWORD", "bk_pass")

    store: dict[str, dict] = {"txs": {}, "invoices": {}, "subs": {}}
    growth_plan = SimpleNamespace(
        code="growth", name="Growth", price_bdt=39900, price_usd=335,
        included_minutes=8000, max_seats=20, max_concurrency=30,
    )

    async def fake_create_pending(org_id, *, gateway, external_tx_id, plan_code, subtotal_bdt, gateway_payment_id=None, currency="BDT"):
        inv = compute_bdt_invoice(subtotal_bdt)
        tx = SimpleNamespace(
            id=len(store["txs"]) + 1,
            organization_id=org_id,
            gateway=gateway,
            external_tx_id=external_tx_id,
            gateway_payment_id=gateway_payment_id,
            plan_code=plan_code,
            currency=currency,
            amount_bdt=inv["total_bdt"],
            vat_bdt=inv["vat_bdt"],
            status="PENDING",
        )
        store["txs"][external_tx_id] = tx
        return tx

    async def fake_get_tx(*, external_tx_id=None, gateway_payment_id=None):
        for tx in store["txs"].values():
            if external_tx_id and tx.external_tx_id == external_tx_id:
                return tx
            if gateway_payment_id and (tx.gateway_payment_id == gateway_payment_id or tx.external_tx_id == gateway_payment_id):
                return tx
        return None

    async def fake_finalize(external_tx_id, *, expected_gateway, paid_amount_bdt, currency="BDT", gateway_payment_id=None, mushak_bin=None):
        tx = store["txs"].get(external_tx_id)
        if not tx:
            raise ValueError("Unknown tx")
        if tx.gateway != expected_gateway:
            raise ValueError("Gateway mismatch")
        if currency.upper() != tx.currency.upper():
            raise ValueError("Currency mismatch")
        if int(paid_amount_bdt) != int(tx.amount_bdt):
            raise ValueError("Amount mismatch")
        if tx.status == "VERIFIED":
            return tx, store["invoices"][external_tx_id], True
        tx.status = "VERIFIED"
        if gateway_payment_id and not tx.gateway_payment_id:
            tx.gateway_payment_id = gateway_payment_id
        store["subs"][tx.organization_id] = SimpleNamespace(plan_code=tx.plan_code, status="active", gateway="bkash")
        inv = SimpleNamespace(id=1, invoice_number=f"CP-{tx.organization_id}-{external_tx_id}")
        store["invoices"][external_tx_id] = inv
        return tx, inv, False

    mock_db = MagicMock()
    mock_db.get_subscription_plan = AsyncMock(return_value=growth_plan)
    mock_db.list_subscription_plans = AsyncMock(return_value=[growth_plan])
    mock_db.create_pending_payment_tx = AsyncMock(side_effect=fake_create_pending)
    mock_db.get_payment_tx_by_gateway_or_external_id = AsyncMock(side_effect=fake_get_tx)
    mock_db.finalize_verified_payment_tx = AsyncMock(side_effect=fake_finalize)

    bkash_scenario = {"mode": "tampered_amount"}

    async def fake_httpx_post(self, url, **kwargs):
        resp = MagicMock()
        if url.endswith("/token/grant"):
            resp.json.return_value = {"id_token": "tok-123"}
        elif url.endswith("/checkout/create"):
            resp.json.return_value = {"paymentID": "PAY-BK-1", "bkashURL": "https://bkash.test/pay/1"}
        elif url.endswith("/checkout/execute"):
            tran_id = next(iter(store["txs"]))
            if bkash_scenario["mode"] == "tampered_amount":
                resp.json.return_value = {
                    "transactionStatus": "Completed",
                    "trxID": "TRX-BAD",
                    "amount": "100",
                    "currency": "BDT",
                    "merchantInvoiceNumber": tran_id,
                }
            elif bkash_scenario["mode"] == "execute_ambiguous_query_ok":
                resp.json.return_value = {"statusCode": "2029", "statusMessage": "Pending"}
        elif url.endswith("/payment/status"):
            tran_id = next(iter(store["txs"]))
            resp.json.return_value = {
                "transactionStatus": "Completed",
                "trxID": "TRX-BK-777",
                "amount": str(compute_bdt_invoice(39900)["total_bdt"]),
                "currency": "BDT",
                "merchantInvoiceNumber": tran_id,
            }
        return resp

    client = TestClient(_make_billing_app(org_id=10))
    with (
        patch("api.routes.billing_superadmin.db_client", mock_db),
        patch("httpx.AsyncClient.post", new=fake_httpx_post),
    ):
        r_chk = client.post("/api/v1/billing/checkout", json={"gateway": "bkash", "plan_code": "growth"})
        assert r_chk.status_code == 200
        assert r_chk.json()["payment_id"] == "PAY-BK-1"

        # Tampered amount from gateway response -> rejected 400, subscription NOT activated
        r_bad = client.post(
            "/api/v1/billing/webhooks/bkash",
            json={"paymentID": "PAY-BK-1", "organization_id": 999, "plan_code": "enterprise"},
        )
        assert r_bad.status_code == 400
        assert 999 not in store["subs"]
        assert 10 not in store["subs"]

        # Execute ambiguous -> Query Payment verifies Completed -> activates org 10 on growth (NOT caller's org 999 / enterprise!)
        bkash_scenario["mode"] = "execute_ambiguous_query_ok"
        r_ok = client.get("/api/v1/billing/bkash/callback?paymentID=PAY-BK-1&status=success")
        assert r_ok.status_code == 200
        assert r_ok.json()["trx_id"] == "TRX-BK-777"
        assert store["subs"][10].plan_code == "growth"
        assert len(store["invoices"]) == 1

        # Replay callback -> idempotent 200, still only 1 invoice
        r_rep = client.post("/api/v1/billing/webhooks/bkash", json={"paymentID": "PAY-BK-1"})
        assert r_rep.status_code == 200
        assert r_rep.json()["idempotent_replay"] is True
        assert len(store["invoices"]) == 1


def test_2_sslcommerz_rejects_unknown_tx_and_amount_mismatch(monkeypatch):
    """Verify SSLCommerz IPN rejects unknown tran_id (404), validation failure (400), and amount tampering (400)."""
    monkeypatch.setenv("SSLCOMMERZ_STORE_ID", "store_1")
    monkeypatch.setenv("SSLCOMMERZ_STORE_PASSWD", "pass_1")
    monkeypatch.setenv("SSLCOMMERZ_VERIFY_ORDER_API", "true")

    tx_record = SimpleNamespace(
        id=1,
        organization_id=10,
        gateway="sslcommerz",
        external_tx_id="TX-KNOWN-1",
        gateway_payment_id=None,
        plan_code="starter",
        currency="BDT",
        amount_bdt=17135,
        vat_bdt=2235,
        status="PENDING",
    )

    async def fake_get_tx(*, external_tx_id=None, gateway_payment_id=None):
        return tx_record if external_tx_id == "TX-KNOWN-1" else None

    async def fake_finalize(external_tx_id, *, expected_gateway, paid_amount_bdt, currency="BDT", gateway_payment_id=None, mushak_bin=None):
        if int(paid_amount_bdt) != tx_record.amount_bdt:
            raise ValueError("Amount mismatch")
        tx_record.status = "VERIFIED"
        return tx_record, SimpleNamespace(id=1), False

    mock_db = MagicMock()
    mock_db.get_payment_tx_by_gateway_or_external_id = AsyncMock(side_effect=fake_get_tx)
    mock_db.finalize_verified_payment_tx = AsyncMock(side_effect=fake_finalize)

    client = TestClient(_make_billing_app(org_id=10))
    with patch("api.routes.billing_superadmin.db_client", mock_db):
        # 1. Unknown tran_id with valid signature -> 404
        unknown_payload = {"tran_id": "TX-UNKNOWN", "val_id": "V1", "verify_key": "tran_id,val_id"}
        unknown_payload["verify_sign"] = sign_sslcommerz_payload(unknown_payload, "pass_1")
        assert client.post("/api/v1/billing/webhooks/sslcommerz", data=unknown_payload).status_code == 404

        # 2. Validation API returns tampered amount -> 400
        tamper_resp = MagicMock()
        tamper_resp.json.return_value = {"status": "VALID", "tran_id": "TX-KNOWN-1", "amount": "50.00", "currency_type": "BDT"}
        known_payload = {"tran_id": "TX-KNOWN-1", "val_id": "V1", "amount": "17135.00", "verify_key": "amount,tran_id,val_id"}
        known_payload["verify_sign"] = sign_sslcommerz_payload(known_payload, "pass_1")
        with patch("httpx.AsyncClient.get", AsyncMock(return_value=tamper_resp)):
            assert client.post("/api/v1/billing/webhooks/sslcommerz", data=known_payload).status_code == 400

        # 3. Validation API matches exact BDT total -> 200
        ok_resp = MagicMock()
        ok_resp.json.return_value = {"status": "VALIDATED", "tran_id": "TX-KNOWN-1", "amount": "17135.00", "currency_type": "BDT"}
        with patch("httpx.AsyncClient.get", AsyncMock(return_value=ok_resp)):
            r_ok = client.post("/api/v1/billing/webhooks/sslcommerz", data=known_payload)
        assert r_ok.status_code == 200
        assert r_ok.json()["status"] == "verified"


def test_3_mps_disabled_and_local_usage_routes_without_external_calls():
    """Verify MPS flags are locked off and billing usage routes serve local CallPilot data cleanly."""
    assert ENABLE_MPS is False
    assert MPS_API_URL == ""

    mock_db = MagicMock()
    mock_db.get_org_subscription = AsyncMock(
        return_value=SimpleNamespace(id=3, plan_code="growth", minutes_used=125, status="active")
    )
    mock_db.get_subscription_plan = AsyncMock(return_value=SimpleNamespace(included_minutes=8000))
    mock_db.list_invoices = AsyncMock(
        return_value=[
            SimpleNamespace(
                id=9,
                invoice_number="CP-10-TX1",
                total_bdt=45885,
                status="PAID",
                issued_at=datetime(2026, 12, 5, tzinfo=UTC),
            )
        ]
    )

    client = TestClient(_make_billing_app(org_id=10))
    with patch("api.routes.organization_usage.db_client", mock_db):
        r_credits = client.get("/api/v1/organizations/billing/credits")
        assert r_credits.status_code == 200
        assert r_credits.json()["total_quota"] == 8000.0
        assert r_credits.json()["total_credits_used"] == 125.0

        r_pay = client.get("/api/v1/organizations/billing/payments")
        assert r_pay.status_code == 200
        assert r_pay.json()["payments"][0]["currency"] == "BDT"

        assert client.post("/api/v1/organizations/usage/mps-credits/purchase-url").status_code == 410


@pytest.mark.asyncio
async def test_4_real_pg17_non_superuser_subscription_plans_and_pending_tx_roundtrip():
    """Verify seeded subscription_plans + pending TX -> verified -> idempotent replay against live PG17 as callpilot_app."""
    pg_url = os.getenv("CALLPILOT_PG_APP_TEST_URL")
    if not pg_url:
        pytest.skip("CALLPILOT_PG_APP_TEST_URL not set")

    client = DBClient(pg_url)
    suffix = uuid.uuid4().hex[:8]
    org_id = None
    try:
        plans = await client.list_subscription_plans()
        assert {p.code for p in plans} >= {"starter", "growth", "enterprise"}

        async with client.superadmin_session() as s:
            org = OrganizationModel(
                provider_id=f"h4-org-{suffix}",
                name=f"H4 Org {suffix}",
                public_uuid=str(uuid.uuid4()),
            )
            s.add(org)
            await s.flush()
            org_id = org.id

        tran_id = f"CP-{org_id}-{suffix.upper()}"
        growth = await client.get_subscription_plan("growth")
        assert growth is not None
        pending = await client.create_pending_payment_tx(
            org_id,
            gateway="bkash",
            external_tx_id=tran_id,
            gateway_payment_id=f"PAY-{suffix}",
            plan_code="growth",
            subtotal_bdt=growth.price_bdt,
        )
        assert pending.status == "PENDING"
        assert pending.amount_bdt == compute_bdt_invoice(growth.price_bdt)["total_bdt"]

        # Reject tampered amount cleanly
        with pytest.raises(ValueError, match="Amount mismatch"):
            await client.finalize_verified_payment_tx(
                tran_id,
                expected_gateway="bkash",
                paid_amount_bdt=1,
                currency="BDT",
            )

        # Finalize exact BDT total
        tx1, inv1, replay1 = await client.finalize_verified_payment_tx(
            tran_id,
            expected_gateway="bkash",
            paid_amount_bdt=pending.amount_bdt,
            currency="BDT",
            gateway_payment_id=f"TRX-{suffix}",
        )
        assert replay1 is False
        assert tx1.status == "VERIFIED"
        assert inv1.total_bdt == pending.amount_bdt

        sub = await client.get_org_subscription(org_id)
        assert sub is not None and sub.plan_code == "growth" and sub.status == "active"

        # Replay by paymentID returns existing TX + invoice without creating duplicate invoice
        tx_by_pid = await client.get_payment_tx_by_gateway_or_external_id(gateway_payment_id=f"PAY-{suffix}")
        assert tx_by_pid is not None and tx_by_pid.status == "VERIFIED"
        tx2, inv2, replay2 = await client.finalize_verified_payment_tx(
            tran_id,
            expected_gateway="bkash",
            paid_amount_bdt=pending.amount_bdt,
            currency="BDT",
        )
        assert replay2 is True
        assert inv2.id == inv1.id
        invoices = await client.list_invoices(org_id)
        assert len(invoices) == 1
    finally:
        if org_id is not None:
            async with client.superadmin_session() as s:
                await s.execute(text("DELETE FROM invoices WHERE organization_id = :o"), {"o": org_id})
                await s.execute(text("DELETE FROM payment_transactions WHERE organization_id = :o"), {"o": org_id})
                await s.execute(text("DELETE FROM org_subscriptions WHERE organization_id = :o"), {"o": org_id})
                await s.execute(text("DELETE FROM organizations WHERE id = :o"), {"o": org_id})
        await client.engine.dispose()
