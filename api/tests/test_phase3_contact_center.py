"""Phase 3 Gate Tests: Agent states, AI-to-human handoff SSE + Last-Event-ID, supervisor monitor RBAC & audit log."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.contact_center import router as cc_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.contact_center.call_ownership import register_call_ownership
from api.services.contact_center.event_hub import ContactCenterEventHub


def _app_for_role(role: Role, org_id: int = 1) -> FastAPI:
    app = FastAPI()
    app.include_router(cc_router, prefix="/api/v1")
    ctx = AuthContext(
        user=SimpleNamespace(id=10, email="agent@org1.bd", selected_organization_id=org_id),
        organization_id=org_id,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    return app


def test_event_hub_tenant_isolation_and_last_event_id_replay():
    hub = ContactCenterEventHub()
    e1 = hub.publish(1, "handoff.incoming", {"call_uuid": "c1"})
    e2 = hub.publish(1, "agent.state_changed", {"status": "READY"})
    hub.publish(2, "handoff.incoming", {"call_uuid": "org2-call"})

    replayed = hub.replay_since(1, e1.event_id)
    assert len(replayed) == 1
    assert replayed[0].event_id == e2.event_id
    assert all(e.organization_id == 1 for e in replayed)


def test_ai_to_human_handoff_and_call_controls():
    client = TestClient(_app_for_role(Role.AGENT, org_id=1))
    res = client.post(
        "/api/v1/cc/handoff",
        json={
            "call_uuid": "call-bd-100",
            "caller_phone": "01712345678",
            "queue_name": "mfs_support",
            "ai_summary": "Customer reported failed bKash cash-out.",
            "transcript": [{"speaker": "Customer", "text": "আমার বিকাশ লেনদেন ব্যর্থ হয়েছে"}],
            "sentiment": "negative",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["caller_e164"] == "+8801712345678"
    assert "uuid_transfer call-bd-100 queue_mfs_support XML org_1" in body["esl_command"]

    hold_res = client.post("/api/v1/cc/calls/call-bd-100/hold?hold=true")
    assert hold_res.status_code == 200
    assert hold_res.json()["esl_command"] == "api uuid_hold call-bd-100"


async def test_supervisor_monitor_rbac_and_audit_log():
    await register_call_ownership("call-bd-100", organization_id=1)

    # AGENT must be rejected with 403
    agent_client = TestClient(_app_for_role(Role.AGENT))
    r_agent = agent_client.post(
        "/api/v1/cc/supervisor/calls/call-bd-100/monitor",
        json={"supervisor_uuid": "sup-1", "mode": "whisper"},
    )
    assert r_agent.status_code == 403

    # SUPERVISOR succeeds and writes audit log
    sup_client = TestClient(_app_for_role(Role.SUPERVISOR))
    mock_audit = AsyncMock()
    with patch("api.routes.contact_center.db_client.create_audit_log", mock_audit):
        r_sup = sup_client.post(
            "/api/v1/cc/supervisor/calls/call-bd-100/monitor",
            json={"supervisor_uuid": "sup-1", "mode": "barge"},
        )
        assert r_sup.status_code == 200
        assert r_sup.json()["esl_command"] == "api uuid_eavesdrop sup-1 call-bd-100 b"
        mock_audit.assert_awaited_once()
