"""Production hardening integration tests covering Phases 1–5."""

import ast
from datetime import UTC, datetime, timedelta
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from api.constants import validate_production_secrets
from api.routes.auth import router as auth_router
from api.routes.billing_superadmin import router as billing_router
from api.routes.call_intelligence import router as intel_router
from api.routes.contact_center import router as cc_router
from api.routes.crm_kb_compliance import router as crm_router
from api.routes.env_settings import router as env_settings_router
from api.routes.org_admin import router as org_router
from api.routes.telephony_bd import router as telephony_bd_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.billing.bd_gateways import sign_sslcommerz_payload
from api.services.campaign.campaign_call_dispatcher import CampaignCallDispatcher


def _make_ctx(org_id: int = 10, role: Role = Role.ORG_ADMIN) -> AuthContext:
    user = SimpleNamespace(id=42, email="admin@callpilot.ai", is_superuser=(role == Role.SUPER_ADMIN))
    return AuthContext(
        user=user,
        organization_id=org_id,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )


def test_1_fail_closed_rls_migration_and_secret_validation():
    """Verify migration enforces FORCE ROW LEVEL SECURITY with zero fail-open IS NULL bypass, and secrets fail fast."""
    mig_path = Path(
        "api/alembic/versions/c7a07f6e7a07_callpilot_fail_closed_rls_and_kb_suggestions.py"
    )
    src = mig_path.read_text(encoding="utf-8")
    upgrade_section = src.split("def downgrade()")[0]
    assert "FORCE ROW LEVEL SECURITY" in upgrade_section
    assert "NULLIF(current_setting('app.current_org_id', true), '') IS NULL" not in upgrade_section
    assert "kb_faq_suggestions" in upgrade_section

    # Startup secret validation fails fast in production
    with pytest.raises(RuntimeError, match="OSS_JWT_SECRET"):
        validate_production_secrets(
            environment="production",
            jwt_secret="change-me-in-production",
            encryption_key="valid-key",
        )
    with pytest.raises(RuntimeError, match="CREDENTIAL_ENCRYPTION_KEY"):
        validate_production_secrets(
            environment="production",
            jwt_secret="strong-random-secret",
            encryption_key="",
        )
    # Local/test allows defaults
    validate_production_secrets(
        environment="test",
        jwt_secret="change-me-in-production",
        encryption_key="",
    )


def _extract_router_paths_from_ast(py_file: Path) -> list[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"))
    prefix = ""
    paths: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "router" and isinstance(node.value, ast.Call):
                    for kw in node.value.keywords:
                        if kw.arg == "prefix" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            prefix = kw.value.value
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                    if dec.func.attr in {"get", "post", "put", "patch", "delete"} and dec.args:
                        arg0 = dec.args[0]
                        if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                            paths.append(f"/api/v1{prefix}{arg0.value}")
    return paths


def test_2_all_ui_api_fetch_paths_match_registered_fastapi_routes():
    """Verify every /api/v1/... path called by CallPilot (workspace) and (auth) UI pages exists on FastAPI."""
    app = FastAPI()
    for r in (
        auth_router,
        org_router,
        telephony_bd_router,
        cc_router,
        crm_router,
        intel_router,
        billing_router,
        env_settings_router,
    ):
        app.include_router(r, prefix="/api/v1")

    all_paths: list[str] = [getattr(route, "path", "") for route in app.routes if getattr(route, "path", None)]
    for extra_file in (
        Path("api/routes/campaign.py"),
        Path("api/routes/knowledge_base.py"),
        Path("api/routes/workflow.py"),
    ):
        all_paths.extend(_extract_router_paths_from_ast(extra_file))

    registered_patterns: list[re.Pattern[str]] = [
        re.compile("^" + re.sub(r"\{[^/]+\}", r"[^/]+", p.rstrip("/")) + "/?$")
        for p in all_paths
    ]

    ui_dirs = [Path("ui/src/app/(workspace)"), Path("ui/src/app/(auth)")]
    path_re = re.compile(r'["`](/api/v1/[a-zA-Z0-9_\-/${}.]+)')
    missing: list[tuple[str, str]] = []

    for base in ui_dirs:
        for tsx in base.rglob("*.tsx"):
            content = tsx.read_text(encoding="utf-8")
            for match in path_re.finditer(content):
                raw_path = match.group(1).split("?")[0]
                normalized = re.sub(r"\$\{[^}]+\}", "123", raw_path)
                if not any(p.match(normalized) for p in registered_patterns):
                    missing.append((str(tsx), raw_path))

    assert missing == [], f"Unmatched UI API paths (would 404): {missing}"


def test_3_sslcommerz_form_ipn_and_duplicate_idempotency(monkeypatch):
    """Verify SSLCommerz form-encoded IPN succeeds and duplicate delivery is idempotent (HTTP 200)."""
    monkeypatch.setenv("SSLCOMMERZ_STORE_PASSWD", "test_store_pass")
    app = FastAPI()
    app.include_router(billing_router, prefix="/api/v1")

    seen_txs: dict[str, tuple] = {}
    tx_row = SimpleNamespace(
        id=1,
        organization_id=10,
        gateway="sslcommerz",
        external_tx_id="TX-IDEMPOTENT-001",
        plan_code="growth",
        currency="BDT",
        amount_bdt=45885,
        status="PENDING",
    )

    async def fake_get_tx(*, external_tx_id=None, gateway_payment_id=None):
        return tx_row if external_tx_id == "TX-IDEMPOTENT-001" else None

    async def fake_finalize(external_tx_id, *, expected_gateway, paid_amount_bdt, currency="BDT", gateway_payment_id=None, mushak_bin=None):
        assert expected_gateway == "sslcommerz"
        assert int(paid_amount_bdt) == 45885
        assert currency == "BDT"
        replay = external_tx_id in seen_txs
        if not replay:
            tx_row.status = "VERIFIED"
            seen_txs[external_tx_id] = (
                tx_row,
                SimpleNamespace(id=1, invoice_number=f"CP-10-{external_tx_id}"),
            )
        return seen_txs[external_tx_id][0], seen_txs[external_tx_id][1], replay

    form_fields = {
        "tran_id": "TX-IDEMPOTENT-001",
        "val_id": "VAL-999",
        "amount": "45885",
        "value_a": "10",
        "value_b": "growth",
        "verify_key": "amount,tran_id,val_id",
    }
    form_fields["verify_sign"] = sign_sslcommerz_payload(form_fields, "test_store_pass")

    with (
        patch(
            "api.routes.billing_superadmin.db_client.get_payment_tx_by_gateway_or_external_id",
            side_effect=fake_get_tx,
        ),
        patch(
            "api.routes.billing_superadmin.db_client.finalize_verified_payment_tx",
            side_effect=fake_finalize,
        ),
    ):
        client = TestClient(app)
        r1 = client.post(
            "/api/v1/billing/webhooks/sslcommerz",
            data=form_fields,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        r2 = client.post(
            "/api/v1/billing/webhooks/sslcommerz",
            data=form_fields,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["tran_id"] == "TX-IDEMPOTENT-001"
    assert len(seen_txs) == 1


@pytest.mark.asyncio
async def test_4_campaign_dispatcher_blocks_dnd_and_unconsented():
    """Verify CampaignCallDispatcher enforces server-side DND and PDPA consent before dialing."""
    dispatcher = CampaignCallDispatcher()
    campaign = SimpleNamespace(
        id=1,
        organization_id=10,
        created_by=1,
        telephony_configuration_id=1,
        workflow_id=1,
    )
    queued_dnd = SimpleNamespace(id=101, context_variables={"phone_number": "+8801712345678"}, source_uuid="s1")
    queued_noconsent = SimpleNamespace(id=102, context_variables={"phone_number": "+8801812345678"}, source_uuid="s2")
    slot = MagicMock()

    with (
        patch.object(dispatcher, "_ensure_campaign_running", new_callable=AsyncMock),
        patch.object(dispatcher, "release_call_slot", new_callable=AsyncMock),
        patch(
            "api.services.campaign.campaign_call_dispatcher.db_client.get_active_dnd_set",
            new_callable=AsyncMock,
            return_value={"+8801712345678"},
        ),
        patch(
            "api.services.campaign.campaign_call_dispatcher.db_client.get_consented_phone_set",
            new_callable=AsyncMock,
            return_value={"+8801712345678"},
        ),
    ):
        with pytest.raises(ValueError, match="compliance gate"):
            await dispatcher.dispatch_call(queued_dnd, campaign, slot)
        with pytest.raises(ValueError, match="compliance gate"):
            await dispatcher.dispatch_call(queued_noconsent, campaign, slot)


def test_5_presigned_recording_url_and_cross_tenant_404():
    """Verify recording-url returns a real presigned URL for owned CDR and 404 for cross-tenant call_uuid."""
    app = FastAPI()
    app.include_router(intel_router, prefix="/api/v1")
    app.dependency_overrides[get_auth_context] = lambda: _make_ctx(org_id=10)

    owned_cdr = SimpleNamespace(
        call_uuid="call-org10-abc",
        organization_id=10,
        recording_s3_key="10/recordings/call-org10-abc.wav",
    )

    async def fake_get_cdr(org_id: int, call_uuid: str):
        if org_id == 10 and call_uuid == "call-org10-abc":
            return owned_cdr
        return None

    with (
        patch("api.routes.call_intelligence.db_client.get_cdr_by_uuid", side_effect=fake_get_cdr),
        patch("api.routes.call_intelligence.db_client.create_audit_log", new_callable=AsyncMock),
        patch(
            "api.routes.call_intelligence.storage_fs.aget_signed_url",
            new_callable=AsyncMock,
            return_value="http://minio:9000/voice-audio/10/recordings/call-org10-abc.wav?X-Amz-Signature=deadbeef",
        ),
    ):
        client = TestClient(app)
        ok = client.get("/api/v1/calls/call-org10-abc/recording-url")
        not_found = client.get("/api/v1/calls/call-org99-other/recording-url")

    assert ok.status_code == 200
    body = ok.json()
    assert body["url"].startswith("http://minio:9000/voice-audio/10/recordings/call-org10-abc.wav")
    assert body["expires_in_seconds"] == 900
    assert not_found.status_code == 404
