"""Real SQLAlchemy async DB integration tests across Phases 3-6 repos + ESL listener."""

from unittest.mock import patch

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from api.db.contact_center_client import ContactCenterClient
from api.db.crm_kb_client import CRMKBComplianceClient
from api.db.intelligence_billing_client import IntelligenceBillingClient
from api.db.models import (
    AgentStateModel,
    CallDetailRecordModel,
    CallWrapUpModel,
    CustomerConsentModel,
    CustomerModel,
    DNCNumberModel,
    InvoiceModel,
    KBFAQModel,
    OrgSubscriptionModel,
    PaymentTransactionModel,
    QueueModel,
    TicketModel,
)
from api.services.voice.freeswitch_esl_listener import handle_esl_event, parse_esl_event_block


class _TestDB(ContactCenterClient, CRMKBComplianceClient, IntelligenceBillingClient):
    def __init__(self, engine):
        self.engine = engine
        self.async_session = async_sessionmaker(bind=engine, expire_on_commit=False)


PHASE3_6_TABLES = [
    AgentStateModel.__table__,
    QueueModel.__table__,
    CallWrapUpModel.__table__,
    CustomerModel.__table__,
    TicketModel.__table__,
    KBFAQModel.__table__,
    DNCNumberModel.__table__,
    CustomerConsentModel.__table__,
    CallDetailRecordModel.__table__,
    OrgSubscriptionModel.__table__,
    PaymentTransactionModel.__table__,
    InvoiceModel.__table__,
]


@pytest.mark.asyncio
async def test_real_sqlalchemy_crud_and_tenant_isolation_across_phases_3_to_6():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        for tbl in PHASE3_6_TABLES:
            await conn.run_sync(tbl.create)

    db = _TestDB(engine)

    # Phase 3: Agent state, queue, wrap-up isolated between Org 1 and Org 2
    s1 = await db.upsert_agent_state(1, 10, status="READY")
    await db.upsert_agent_state(2, 20, status="NOT_READY", reason="BREAK")
    assert s1.status == "READY"
    assert len(await db.list_agent_states(1)) == 1
    assert (await db.list_agent_states(2))[0].reason == "BREAK"

    q1 = await db.create_queue(1, name="mfs_support", sla_seconds=25)
    assert q1.name == "mfs_support"
    assert len(await db.list_queues(2)) == 0

    # Phase 4: CRM Customer + Ticket + KB FAQ + DND/Consent isolated per org
    c1 = await db.upsert_customer(1, raw_phone="01712345678", name="Rahim")
    await db.upsert_customer(2, raw_phone="01712345678", name="Karim")
    assert len(await db.list_customers(1, search="Rahim")) == 1
    assert len(await db.list_customers(2, search="Rahim")) == 0

    t1 = await db.create_ticket(1, customer_id=c1.id, subject="bKash failed tx", priority="HIGH")
    assert t1.status == "OPEN"
    assert len(await db.list_tickets(1)) == 1
    assert len(await db.list_tickets(2)) == 0

    await db.create_faq(1, question="চার্জ কত?", answer="প্রতি হাজারে ১৮.৫০ টাকা।", language="bn-BD")
    assert len(await db.list_faqs(1)) == 1
    assert len(await db.list_faqs(2)) == 0

    await db.upsert_dnc_number(1, raw_phone="01711112222", source="VOICE_OPTOUT")
    await db.record_customer_consent(1, raw_phone="01733334444", consent_given=True)
    assert "+8801711112222" in await db.get_active_dnd_set(1)
    assert "+8801711112222" not in await db.get_active_dnd_set(2)
    assert "+8801733334444" in await db.get_consented_phone_set(1)

    # Phase 5: CDR persistence + Analytics overview + FreeSWITCH ESL hangup -> CDR
    raw_esl = (
        "Event-Name: CHANNEL_HANGUP_COMPLETE\n"
        "Unique-ID: fs-call-888\n"
        "variable_callpilot_org_id: 1\n"
        "variable_billsec: 95\n"
        "Caller-Caller-ID-Number: 01712345678\n"
        "Caller-Destination-Number: +8809612000111\n"
        "Call-Direction: inbound\n"
        "variable_callpilot_disclosure_played: true\n"
        "Hangup-Cause: NORMAL_CLEARING\n"
    )
    evt = parse_esl_event_block(raw_esl)
    assert evt is not None and evt.organization_id == 1
    with patch("api.services.voice.freeswitch_esl_listener.db_client", db):
        await handle_esl_event(evt)

    cdrs_org1 = await db.list_cdrs(1)
    assert len(cdrs_org1) == 1
    assert cdrs_org1[0].call_uuid == "fs-call-888"
    assert cdrs_org1[0].duration_seconds == 95
    assert len(await db.list_cdrs(2)) == 0

    overview = await db.get_analytics_overview(1)
    assert overview["total_calls"] == 1
    assert overview["avg_handling_time_seconds"] == 95.0

    # Phase 6: Subscription + BDT/VAT Mushak Invoice
    sub = await db.upsert_org_subscription(1, plan_code="growth", status="active", gateway="bkash")
    assert sub.plan_code == "growth"
    tx, inv = await db.record_payment_and_invoice(
        1, gateway="bkash", external_tx_id="BK-9901", subtotal_bdt=39900
    )
    assert tx.amount_bdt == 45885
    assert inv.vat_bdt == 5985
    assert len(await db.list_invoices(1)) == 1
    assert len(await db.list_invoices(2)) == 0

    await engine.dispose()
