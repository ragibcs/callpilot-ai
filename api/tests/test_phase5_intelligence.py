"""Phase 5 Gate Tests: Post-call intelligence, 180d+ BTRC retention lock, audited recording download & CDR CSV export."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.call_intelligence import router as intel_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.intelligence.insights import compute_retention_until, extract_call_insights


def _app_for(role: Role) -> FastAPI:
    app = FastAPI()
    app.include_router(intel_router, prefix="/api/v1")
    ctx = AuthContext(
        user=SimpleNamespace(id=10, email="user@org1.bd", selected_organization_id=1),
        organization_id=1,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    return app


def test_btrc_180_day_retention_lock_enforced():
    with pytest.raises(ValueError):
        compute_retention_until(retention_days=90)
    ok = compute_retention_until(retention_days=180)
    assert ok is not None


def test_bangla_post_call_intelligence_and_dnd_detection():
    insight = extract_call_insights(
        [
            {"speaker": "Customer", "text": "দয়া করে আর কল দেবেন না, আমার বিকাশ লেনদেন ব্যর্থ হয়েছে"},
        ]
    )
    assert insight.dnd_requested is True
    assert insight.sentiment == "negative"
    assert insight.outcome == "dnd_opt_out"
    assert len(insight.action_items) >= 1


def test_audited_recording_download_and_btrc_export_rbac():
    # AGENT cannot bulk-export BTRC CDRs
    agent_client = TestClient(_app_for(Role.AGENT))
    assert agent_client.get("/api/v1/calls/export/btrc-csv").status_code == 403

    # ANALYST can export BTRC CDRs and audit log is written
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    analyst_client = TestClient(_app_for(Role.ANALYST))
    mock_db = SimpleNamespace(
        list_cdrs=AsyncMock(
            return_value=[
                SimpleNamespace(
                    call_uuid="org-1-cdr",
                    direction="INBOUND",
                    caller_e164="+8801712345678",
                    callee_e164="+8809612000111",
                    handler_type="AI_ONLY",
                    duration_seconds=142,
                    started_at=now,
                    retention_until=compute_retention_until(now),
                    disclosure_played=True,
                    outcome="resolved",
                    sentiment="positive",
                )
            ]
        ),
        get_cdr_by_uuid=AsyncMock(
            return_value=SimpleNamespace(
                call_uuid="call-uuid-1",
                recording_s3_key="1/recordings/call-uuid-1.wav",
            )
        ),
        create_audit_log=AsyncMock(),
    )
    with (
        patch("api.routes.call_intelligence.db_client", mock_db),
        patch(
            "api.routes.call_intelligence.storage_fs.aget_signed_url",
            new_callable=AsyncMock,
            return_value="http://minio:9000/voice-audio/1/recordings/call-uuid-1.wav?sig=test",
        ),
    ):
        r_csv = analyst_client.get("/api/v1/calls/export/btrc-csv")
        assert r_csv.status_code == 200
        assert "retention_until_dhaka" in r_csv.text
        assert "+06:00" in r_csv.text

        r_rec = analyst_client.get("/api/v1/calls/call-uuid-1/recording-url")
        assert r_rec.status_code == 200
        assert r_rec.json()["s3_key"] == "1/recordings/call-uuid-1.wav"
        assert mock_db.create_audit_log.await_count == 2
