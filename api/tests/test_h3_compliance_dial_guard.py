"""H3 Hardening Tests: Unified Outbound Compliance, Fail-Closed Quota & Outside-Hours Deferral (C3)."""

import os
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.db.db_client import DBClient
from api.db.models import OrganizationModel, UserModel, WorkflowModel
from api.routes.crm_kb_compliance import router as crm_router
from api.routes.public_agent import ResolvedAgentTarget, router as public_agent_router
from api.routes.telephony import router as telephony_router
from api.services.auth.depends import get_user
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.call_concurrency import CallConcurrencySlot
from api.services.campaign.campaign_call_dispatcher import CampaignCallDispatcher
from api.services.compliance.dial_guard import (
    OutboundComplianceError,
    OutboundDeferredError,
    compute_next_calling_window_utc,
    enforce_outbound_compliance,
)


def _mock_telephony_provider():
    return SimpleNamespace(
        PROVIDER_NAME="twilio",
        WEBHOOK_ENDPOINT="twilio/voice",
        from_numbers=["+8809612000100"],
        validate_config=MagicMock(return_value=True),
        initiate_call=AsyncMock(
            return_value=SimpleNamespace(
                caller_number="+8809612000100",
                provider_metadata={"call_id": "call-ok-1"},
            )
        ),
    )


def test_1_telephony_initiate_call_enforces_dnd_consent_hours_and_fail_closed_quota():
    """Verify POST /telephony/initiate-call blocks DND, missing consent, off-hours, and missing/exhausted subscription BEFORE dialing."""
    app = FastAPI()
    app.include_router(telephony_router, prefix="/api/v1")
    app.dependency_overrides[get_user] = lambda: SimpleNamespace(id=7, selected_organization_id=10)
    client = TestClient(app)

    provider = _mock_telephony_provider()
    mock_db = MagicMock()
    mock_db.get_workflow = AsyncMock(
        return_value=SimpleNamespace(
            id=33,
            user_id=7,
            organization_id=10,
            template_context_variables={},
            released_definition=SimpleNamespace(id=77, template_context_variables={}),
            current_definition=None,
        )
    )
    mock_db.get_draft_version = AsyncMock(return_value=None)
    mock_db.create_workflow_run = AsyncMock(
        return_value=SimpleNamespace(id=501, initial_context={}, logs={})
    )
    mock_db.update_workflow_run = AsyncMock()
    mock_db.get_active_dnd_set = AsyncMock(return_value={"+8801711111111"})
    mock_db.get_consented_phone_set = AsyncMock(return_value={"+8801722222222", "+8801711111111"})
    mock_db.get_configuration = AsyncMock(
        return_value=SimpleNamespace(
            value={"start_hour": 0, "end_hour": 24, "timezone": "Asia/Dhaka"}
        )
    )
    mock_db.get_org_subscription = AsyncMock(
        return_value=SimpleNamespace(plan_code="starter", minutes_used=10, status="active")
    )

    mock_concurrency = SimpleNamespace(
        acquire_org_slot=AsyncMock(),
        bind_workflow_run=AsyncMock(),
        release_slot=AsyncMock(),
        release_workflow_run_slot=AsyncMock(),
    )

    with (
        patch("api.routes.telephony.db_client", mock_db),
        patch("api.routes.telephony.call_concurrency", mock_concurrency),
        patch("api.routes.telephony.resolve_outbound_configuration_id", AsyncMock(return_value=55)),
        patch("api.routes.telephony.get_telephony_provider_by_id", AsyncMock(return_value=provider)),
        patch(
            "api.services.organization_preferences.get_organization_preferences",
            AsyncMock(return_value=SimpleNamespace(test_phone_number=None)),
        ),
        patch(
            "api.routes.telephony.authorize_workflow_run_start",
            AsyncMock(return_value=SimpleNamespace(has_quota=True, error_message=None)),
        ),
        patch("api.routes.telephony.get_backend_endpoints", AsyncMock(return_value=("https://api.example", None))),
    ):
        # 1. DND blocked -> 403, slot never acquired, provider never called
        r_dnd = client.post(
            "/api/v1/telephony/initiate-call",
            json={"workflow_id": 33, "phone_number": "01711111111"},
        )
        assert r_dnd.status_code == 403
        assert "dnd_blocked" in r_dnd.json()["detail"]
        mock_concurrency.acquire_org_slot.assert_not_awaited()
        provider.initiate_call.assert_not_awaited()

        # 2. Missing consent -> 403
        r_noconsent = client.post(
            "/api/v1/telephony/initiate-call",
            json={"workflow_id": 33, "phone_number": "01733333333"},
        )
        assert r_noconsent.status_code == 403
        assert "missing_consent" in r_noconsent.json()["detail"]
        provider.initiate_call.assert_not_awaited()

        # 3. Missing subscription -> fail-closed 402
        mock_db.get_org_subscription.return_value = None
        r_nosub = client.post(
            "/api/v1/telephony/initiate-call",
            json={"workflow_id": 33, "phone_number": "01722222222"},
        )
        assert r_nosub.status_code == 402
        assert "missing_subscription" in r_nosub.json()["detail"]
        provider.initiate_call.assert_not_awaited()

        # 4. Outside calling hours -> 403
        mock_db.get_org_subscription.return_value = SimpleNamespace(
            plan_code="starter", minutes_used=10, status="active"
        )
        current_dhaka_hour = datetime.now(UTC).astimezone(
            compute_next_calling_window_utc().tzinfo
        )
        # Force calling window guaranteed NOT to contain current UTC hour
        other_tz = compute_next_calling_window_utc
        with patch("api.services.compliance.dial_guard.is_within_calling_hours", return_value=False):
            r_hours = client.post(
                "/api/v1/telephony/initiate-call",
                json={"workflow_id": 33, "phone_number": "01722222222"},
            )
        assert r_hours.status_code == 403
        assert "outside_calling_hours" in r_hours.json()["detail"]
        provider.initiate_call.assert_not_awaited()

        # 5. Valid consented, non-DND, inside window, active subscription -> 200 & normalized E.164
        with patch("api.services.compliance.dial_guard.is_within_calling_hours", return_value=True):
            r_ok = client.post(
                "/api/v1/telephony/initiate-call",
                json={"workflow_id": 33, "phone_number": "01722222222"},
            )
        assert r_ok.status_code == 200
        provider.initiate_call.assert_awaited_once()
        assert provider.initiate_call.await_args.kwargs["to_number"] == "+8801722222222"


def test_2_public_agent_routes_enforce_compliance_and_fail_closed_quota():
    """Verify public/embed outbound call endpoints enforce compliance & fail-closed quota before dialing."""
    app = FastAPI()
    app.include_router(public_agent_router, prefix="/api/v1")
    client = TestClient(app)

    provider = _mock_telephony_provider()
    target = ResolvedAgentTarget(
        workflow=SimpleNamespace(
            id=33,
            user_id=99,
            organization_id=20,
            workflow_uuid="wf-uuid-20",
            released_definition=SimpleNamespace(id=77, template_context_variables={}),
            current_definition=None,
            template_context_variables={},
        ),
        organization_id=20,
        identifier_type="trigger_path",
        identifier_value="trig-20",
    )

    mock_db = MagicMock()
    mock_db.get_active_dnd_set = AsyncMock(return_value={"+8801811111111"})
    mock_db.get_consented_phone_set = AsyncMock(return_value={"+8801822222222"})
    mock_db.get_configuration = AsyncMock(return_value=None)
    mock_db.get_org_subscription = AsyncMock(return_value=None)
    mock_db.get_draft_version = AsyncMock(return_value=None)
    mock_db.create_workflow_run = AsyncMock(return_value=SimpleNamespace(id=901, logs={}))
    mock_db.update_workflow_run = AsyncMock()

    mock_concurrency = SimpleNamespace(
        acquire_org_slot=AsyncMock(),
        bind_workflow_run=AsyncMock(),
        release_slot=AsyncMock(),
        release_workflow_run_slot=AsyncMock(),
    )

    with (
        patch("api.routes.public_agent.db_client", mock_db),
        patch("api.routes.public_agent.call_concurrency", mock_concurrency),
        patch("api.routes.public_agent._resolve_trigger_target", AsyncMock(return_value=target)),
        patch(
            "api.routes.public_agent._validate_api_key",
            AsyncMock(return_value=SimpleNamespace(id=1, organization_id=20, created_by=99)),
        ),
        patch("api.routes.public_agent.resolve_outbound_configuration_id", AsyncMock(return_value=55)),
        patch("api.routes.public_agent.get_telephony_provider_by_id", AsyncMock(return_value=provider)),
        patch(
            "api.routes.public_agent.authorize_workflow_run_start",
            AsyncMock(return_value=SimpleNamespace(has_quota=True, error_message=None)),
        ),
        patch("api.routes.public_agent.get_backend_endpoints", AsyncMock(return_value=("https://api.example", None))),
    ):
        r_dnd = client.post("/api/v1/public/agent/trig-20", json={"phone_number": "01811111111"}, headers={"X-API-Key": "k"})
        assert r_dnd.status_code == 403
        assert "dnd_blocked" in r_dnd.json()["detail"]

        r_noconsent = client.post("/api/v1/public/agent/trig-20", json={"phone_number": "01833333333"}, headers={"X-API-Key": "k"})
        assert r_noconsent.status_code == 403
        assert "missing_consent" in r_noconsent.json()["detail"]

        with patch("api.services.compliance.dial_guard.is_within_calling_hours", return_value=True):
            r_nosub = client.post("/api/v1/public/agent/trig-20", json={"phone_number": "01822222222"}, headers={"X-API-Key": "k"})
            assert r_nosub.status_code == 402
            assert "missing_subscription" in r_nosub.json()["detail"]
            provider.initiate_call.assert_not_awaited()

            mock_db.get_org_subscription.return_value = SimpleNamespace(
                plan_code="growth", minutes_used=0, status="active"
            )
            r_ok = client.post("/api/v1/public/agent/trig-20", json={"phone_number": "01822222222"}, headers={"X-API-Key": "k"})
            assert r_ok.status_code == 200
            assert provider.initiate_call.await_args.kwargs["to_number"] == "+8801822222222"


@pytest.mark.asyncio
async def test_3_campaign_dispatcher_defers_outside_hours_and_fails_closed_missing_sub():
    """Verify outside calling hours defers queued_run with scheduled_for instead of marking failed, and missing subscription fails closed."""
    dispatcher = CampaignCallDispatcher()
    campaign = SimpleNamespace(
        id=44,
        organization_id=12,
        workflow_id=9,
        created_by=1,
        telephony_configuration_id=1,
        rate_limit_per_second=1,
        state="running",
        orchestrator_metadata={},
    )
    queued = SimpleNamespace(
        id=401,
        source_uuid="row-1",
        context_variables={"phone_number": "+8801755555555"},
    )
    slot = CallConcurrencySlot(
        organization_id=12,
        slot_id="slot-401",
        max_concurrent=10,
        source="campaign:44",
        scope_key="campaign:44",
    )

    mock_db = MagicMock()
    mock_db.get_campaign_by_id = AsyncMock(return_value=campaign)
    mock_db.get_active_dnd_set = AsyncMock(return_value=set())
    mock_db.get_consented_phone_set = AsyncMock(return_value={"+8801755555555"})
    mock_db.get_configuration = AsyncMock(return_value=None)  # Default 09:00-20:00 Asia/Dhaka
    mock_db.get_org_subscription = AsyncMock(return_value=None)
    mock_db.claim_queued_runs_for_processing = AsyncMock(return_value=[queued])
    mock_db.update_queued_run = AsyncMock()
    mock_db.return_processing_queued_runs_without_workflow = AsyncMock(return_value=0)

    mock_concurrency = SimpleNamespace(
        available_slots=AsyncMock(return_value=5),
        release_workflow_run_slot=AsyncMock(),
        release_slot=AsyncMock(),
    )

    # 21:30 Asia/Dhaka (15:30 UTC) -> next window is tomorrow 09:00 Asia/Dhaka = 03:00 UTC
    late_dhaka_utc = datetime(2026, 12, 5, 15, 30, tzinfo=UTC)
    expected_next_utc = datetime(2026, 12, 6, 3, 0, tzinfo=UTC)
    assert compute_next_calling_window_utc(late_dhaka_utc) == expected_next_utc

    async def fake_enforce(org_id, raw_phone, *, allow_defer=False, db=None):
        return await enforce_outbound_compliance(
            org_id,
            raw_phone,
            allow_defer=allow_defer,
            now_utc=late_dhaka_utc,
            db=db,
        )

    with (
        patch("api.services.campaign.campaign_call_dispatcher.db_client", mock_db),
        patch("api.services.campaign.campaign_call_dispatcher.call_concurrency", mock_concurrency),
        patch("api.services.campaign.campaign_call_dispatcher.enforce_outbound_compliance", side_effect=fake_enforce),
        patch.object(dispatcher, "_ensure_campaign_running", new_callable=AsyncMock),
        patch.object(dispatcher, "get_provider_for_campaign", AsyncMock(return_value=_mock_telephony_provider())),
        patch.object(dispatcher, "acquire_concurrent_slot", AsyncMock(return_value=slot)),
        patch("api.services.campaign.campaign_call_dispatcher.circuit_breaker.pause_on_provider_error", new_callable=AsyncMock) as mock_cb,
    ):
        result = await dispatcher.process_batch_result(44, batch_size=5)

    assert result.processed == 0
    mock_cb.assert_not_awaited()
    mock_concurrency.release_slot.assert_awaited_once_with(slot)
    mock_db.update_queued_run.assert_awaited_once_with(
        queued_run_id=401,
        state="queued",
        claimed_at=None,
        scheduled_for=expected_next_utc,
        retry_reason="outside_calling_hours",
    )

    # Inside calling hours with missing subscription -> fail closed
    noon_dhaka_utc = datetime(2026, 12, 5, 6, 0, tzinfo=UTC)
    with pytest.raises(OutboundComplianceError, match="missing_subscription"):
        await enforce_outbound_compliance(
            12,
            "+8801755555555",
            allow_defer=True,
            now_utc=noon_dhaka_utc,
            db=mock_db,
        )


def test_4_configurable_calling_hours_rbac_and_next_window():
    """Verify ORG_ADMIN can configure calling hours with audit log, AGENT gets 403 on PUT, invalid hours get 422."""
    app = FastAPI()
    app.include_router(crm_router, prefix="/api/v1")

    role_holder = {"role": Role.AGENT}
    app.dependency_overrides[get_auth_context] = lambda: AuthContext(
        user=SimpleNamespace(id=5, email="u@org.bd", selected_organization_id=1),
        organization_id=1,
        role=role_holder["role"],
        is_superadmin=False,
        ip_address="127.0.0.1",
    )
    client = TestClient(app)

    saved_cfg = {}

    async def fake_upsert(org_id, key, value):
        saved_cfg[(org_id, key)] = SimpleNamespace(value=value)
        return saved_cfg[(org_id, key)]

    async def fake_get(org_id, key):
        return saved_cfg.get((org_id, key))

    mock_db = SimpleNamespace(
        upsert_configuration=AsyncMock(side_effect=fake_upsert),
        get_configuration=AsyncMock(side_effect=fake_get),
        create_audit_log=AsyncMock(),
    )

    with patch("api.routes.crm_kb_compliance.db_client", mock_db):
        assert client.put(
            "/api/v1/compliance/calling-hours",
            json={"start_hour": 10, "end_hour": 18, "timezone": "Asia/Dhaka"},
        ).status_code == 403

        role_holder["role"] = Role.ORG_ADMIN
        assert client.put(
            "/api/v1/compliance/calling-hours",
            json={"start_hour": 20, "end_hour": 9, "timezone": "Asia/Dhaka"},
        ).status_code == 422

        r_put = client.put(
            "/api/v1/compliance/calling-hours",
            json={"start_hour": 10, "end_hour": 18, "timezone": "Asia/Dhaka"},
        )
        assert r_put.status_code == 200
        assert r_put.json() == {
            "organization_id": 1,
            "start_hour": 10,
            "end_hour": 18,
            "timezone": "Asia/Dhaka",
        }
        mock_db.create_audit_log.assert_awaited_once()

        r_get = client.get("/api/v1/compliance/calling-hours")
        assert r_get.status_code == 200
        assert r_get.json()["start_hour"] == 10

    # Pre-open at 07:15 Asia/Dhaka (01:15 UTC) with 10:00 open -> same day 10:00 Dhaka (04:00 UTC)
    pre_open = datetime(2026, 12, 5, 1, 15, tzinfo=UTC)
    assert compute_next_calling_window_utc(pre_open, start_hour=10, end_hour=18) == datetime(
        2026, 12, 5, 4, 0, tzinfo=UTC
    )


@pytest.mark.asyncio
async def test_5_real_pg17_non_superuser_compliance_and_deferral_roundtrip():
    """Run compliance gate, calling-hours config, and queued_run deferral against real PostgreSQL 17 as callpilot_app."""
    pg_url = os.getenv("CALLPILOT_PG_APP_TEST_URL")
    if not pg_url:
        pytest.skip("CALLPILOT_PG_APP_TEST_URL not set")

    client = DBClient(pg_url)
    suffix = uuid.uuid4().hex[:8]
    org_id = None
    try:
        async with client.superadmin_session() as s:
            org = OrganizationModel(
                provider_id=f"h3-org-{suffix}",
                name=f"H3 Org {suffix}",
                public_uuid=str(uuid.uuid4()),
            )
            s.add(org)
            await s.flush()
            org_id = org.id
            user = UserModel(provider_id=f"h3-user-{suffix}", email=f"h3-{suffix}@test.bd")
            s.add(user)
            await s.flush()
            wf = WorkflowModel(
                name=f"H3 WF {suffix}",
                user_id=user.id,
                organization_id=org.id,
            )
            s.add(wf)
            await s.flush()

        # Seed consented number, calling hours, active subscription, and a queued_run as tenant org_id
        await client.record_customer_consent(org_id, raw_phone="+8801799887766", consent_given=True)
        await client.upsert_org_subscription(org_id, plan_code="starter", status="active")
        await client.upsert_configuration(
            org_id,
            "CALLING_HOURS",
            {"start_hour": 9, "end_hour": 20, "timezone": "Asia/Dhaka"},
        )

        # Verify enforce_outbound_compliance rejects off-hours with OutboundDeferredError
        off_hours_utc = datetime(2026, 12, 5, 16, 0, tzinfo=UTC)  # 22:00 Asia/Dhaka
        with pytest.raises(OutboundDeferredError) as exc_info:
            await enforce_outbound_compliance(
                org_id,
                "01799887766",
                allow_defer=True,
                now_utc=off_hours_utc,
                db=client,
            )
        next_window = exc_info.value.next_window_utc
        assert next_window == datetime(2026, 12, 6, 3, 0, tzinfo=UTC)

        # Verify deferred queued_run is NOT claimed before scheduled_for, and IS claimed at next_window
        from api.db.base_client import reset_db_rls_context, set_db_rls_context

        tok = set_db_rls_context(org_id)
        try:
            campaign = await client.create_campaign(
                name=f"H3 Camp {suffix}",
                workflow_id=wf.id,
                source_type="csv",
                source_id="test.csv",
                user_id=user.id,
                organization_id=org_id,
            )
            q = await client.create_queued_run(
                campaign_id=campaign.id,
                source_uuid=f"src-{suffix}",
                context_variables={"phone_number": "+8801799887766"},
                scheduled_for=next_window,
                retry_reason="outside_calling_hours",
            )
            due_now = await client.claim_queued_runs_for_processing(
                campaign_id=campaign.id,
                scheduled_before=off_hours_utc,
                limit=5,
            )
            assert due_now == []

            due_later = await client.claim_queued_runs_for_processing(
                campaign_id=campaign.id,
                scheduled_before=next_window + timedelta(minutes=1),
                limit=5,
            )
            assert [r.id for r in due_later] == [q.id]
        finally:
            reset_db_rls_context(tok)
    finally:
        if org_id is not None:
            from sqlalchemy import text as sql_text

            async with client.superadmin_session() as s:
                await s.execute(sql_text("DELETE FROM queued_runs WHERE campaign_id IN (SELECT id FROM campaigns WHERE organization_id = :o)"), {"o": org_id})
                await s.execute(sql_text("DELETE FROM campaigns WHERE organization_id = :o"), {"o": org_id})
                await s.execute(sql_text("DELETE FROM workflows WHERE organization_id = :o"), {"o": org_id})
                await s.execute(sql_text("DELETE FROM customer_consents WHERE organization_id = :o"), {"o": org_id})
                await s.execute(sql_text("DELETE FROM org_subscriptions WHERE organization_id = :o"), {"o": org_id})
                await s.execute(sql_text("DELETE FROM organization_configurations WHERE organization_id = :o"), {"o": org_id})
                await s.execute(sql_text("DELETE FROM users WHERE provider_id = :p"), {"p": f"h3-user-{suffix}"})
                await s.execute(sql_text("DELETE FROM organizations WHERE id = :o"), {"o": org_id})
        await client.engine.dispose()
