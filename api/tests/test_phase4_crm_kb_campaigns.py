"""Phase 4 Gate Tests: 1,000-row campaign DND/consent guard, Asia/Dhaka hours, local KB chunker, caller memory & CRM ticket."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.crm_kb_compliance import router as crm_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.compliance.dial_guard import (
    check_outbound_dial_allowed,
    preflight_campaign_contacts,
)
from api.services.crm.memory import build_caller_memory
from api.services.kb.faq_suggest import mine_faq_suggestions
from api.services.kb.local_parser import chunk_text


def test_1000_row_campaign_skips_dnd_and_missing_consent():
    # Generate 1,000 valid BD mobile numbers (+8801700000000 .. +8801700000999)
    all_phones = [f"017{10000000 + i}" for i in range(1000)]
    dnd_set = {f"+88017{10000000 + i}" for i in range(0, 50)}  # 50 DND
    # 900 consented (overlapping 50 DND + 850 clean); 100 missing consent
    consented_set = {f"+88017{10000000 + i}" for i in range(0, 900)}

    # 12:00 Asia/Dhaka = 06:00 UTC (within 09:00-20:00)
    dhaka_noon_utc = datetime(2026, 12, 5, 6, 0, tzinfo=UTC)
    report = preflight_campaign_contacts(
        all_phones,
        dnd_set=dnd_set,
        consented_set=consented_set,
        now_utc=dhaka_noon_utc,
    )
    assert report.total_rows == 1000
    assert report.dnd_excluded_count == 50
    assert report.missing_consent_count == 100
    assert report.invalid_count == 0
    assert len(report.eligible_phones) == 850
    assert report.outside_hours is False

    # 22:00 Asia/Dhaka = 16:00 UTC -> must block outside calling hours
    dhaka_late_utc = datetime(2026, 12, 5, 16, 0, tzinfo=UTC)
    late_check = check_outbound_dial_allowed(
        raw_phone="01710000500",
        dnd_set=dnd_set,
        consented_set=consented_set,
        now_utc=dhaka_late_utc,
    )
    assert late_check.allowed is False
    assert late_check.reason == "outside_calling_hours"


def test_local_bangla_kb_chunker_and_faq_suggestions():
    bangla_doc = " ".join(["মেঘনা ব্যাংকের কার্ড ব্লক করতে ১৬২৩৪ নম্বরে কল করুন।"] * 30)
    chunks = chunk_text(bangla_doc, max_words=60, overlap_words=10)
    assert len(chunks) >= 3
    assert "মেঘনা" in chunks[0].content

    suggestions = mine_faq_suggestions(
        [
            "বিকাশ ক্যাশ আউট চার্জ কত?",
            "বিকাশ ক্যাশ আউট চার্জ কত?",
            "Branch timing on Friday?",
        ],
        min_occurrences=2,
    )
    assert len(suggestions) == 1
    assert suggestions[0].language == "bn-BD"
    assert suggestions[0].occurrences == 2


def test_crm_ticket_from_live_call_and_dnd_audit_log():
    app = FastAPI()
    app.include_router(crm_router, prefix="/api/v1")
    ctx = AuthContext(
        user=SimpleNamespace(id=10, email="agent@org1.bd", selected_organization_id=1),
        organization_id=1,
        role=Role.AGENT,
        is_superadmin=False,
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    client = TestClient(app)

    mock_db = SimpleNamespace(
        upsert_customer=AsyncMock(
            return_value=SimpleNamespace(id=5, name=None, language_pref="bn-BD")
        ),
        create_ticket=AsyncMock(
            return_value=SimpleNamespace(
                id=9,
                call_uuid="call-live-99",
                subject="bKash cash-out refund",
                priority="HIGH",
                status="OPEN",
            )
        ),
        upsert_dnc_number=AsyncMock(
            return_value=SimpleNamespace(
                id=3,
                organization_id=1,
                phone_e164="+8801712345678",
                source="VOICE_OPTOUT",
                reason="Caller requested DND",
            )
        ),
        create_audit_log=AsyncMock(),
    )

    with patch("api.routes.crm_kb_compliance.db_client", mock_db):
        r_ticket = client.post(
            "/api/v1/crm/tickets",
            json={
                "customer_phone": "01712345678",
                "call_uuid": "call-live-99",
                "subject": "bKash cash-out refund",
                "priority": "HIGH",
            },
        )
        assert r_ticket.status_code == 201
        assert r_ticket.json()["customer_phone_e164"] == "+8801712345678"
        assert "bKash cash-out refund" in r_ticket.json()["caller_memory_preview"]

        r_dnd = client.post(
            "/api/v1/compliance/dnc",
            json={"phone": "01712345678", "source": "VOICE_OPTOUT", "reason": "Caller requested DND"},
        )
        assert r_dnd.status_code == 201
        mock_db.create_audit_log.assert_awaited_once()
