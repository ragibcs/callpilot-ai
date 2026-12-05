"""H7 Hardening Tests: Idempotent Bangladesh Demo Seed Script against real PG17 + non-superuser RLS."""

from datetime import UTC, datetime, timedelta
import os
import uuid

import pytest
from sqlalchemy import delete, text

from api.db.db_client import DBClient
from api.db.models import (
    CallDetailRecordModel,
    CustomerConsentModel,
    CustomerModel,
    DNCNumberModel,
    KBFAQModel,
    OrgSubscriptionModel,
    OrganizationModel,
    OrganizationMemberModel,
    QueueModel,
    UserModel,
)
from scripts.seed_callpilot_demo import seed_demo_tenant


@pytest.mark.asyncio
async def test_idempotent_bd_demo_seed_against_pg17_rls():
    pg_url = os.getenv("CALLPILOT_PG_APP_TEST_URL")
    if not pg_url:
        pytest.skip("CALLPILOT_PG_APP_TEST_URL not set")

    client = DBClient(pg_url)
    slug = f"h7-demo-{uuid.uuid4().hex[:8]}"
    org_id: int | None = None
    try:
        first = await seed_demo_tenant(
            client,
            org_slug=slug,
            org_name="H7 Demo Org",
            password="h7-Ephemeral-Seed-Pass!",
        )
        org_id = int(first["organization_id"])
        assert len(first["created_users"]) == 4
        assert first["queues_added"] == 3
        assert first["faqs_added"] == 2
        assert first["customers_seeded"] == 4

        # Second run must be completely idempotent (zero duplicate queues/FAQs/users)
        second = await seed_demo_tenant(
            client,
            org_slug=slug,
            org_name="H7 Demo Org",
        )
        assert second["organization_id"] == org_id
        assert second["created_users"] == []
        assert second["queues_added"] == 0
        assert second["faqs_added"] == 0

        queues = await client.list_queues(org_id)
        assert len(queues) == 3

        dnd = await client.get_active_dnd_set(org_id)
        consented = await client.get_consented_phone_set(org_id)
        assert "+8801911000303" in dnd
        assert "+8801711000101" in consented

        cdr = await client.get_cdr_by_uuid(org_id, f"{slug}-cdr-001")
        assert cdr is not None
        assert cdr.disclosure_played is True
        assert cdr.retention_until >= datetime.now(UTC) + timedelta(days=179)
    finally:
        if org_id is not None:
            async with client.superadmin_session() as s:
                user_ids_res = await s.execute(
                    text("SELECT user_id FROM organization_members WHERE organization_id = :o"),
                    {"o": org_id},
                )
                uids = [r[0] for r in user_ids_res.fetchall()]
                for model in (
                    CallDetailRecordModel,
                    KBFAQModel,
                    CustomerConsentModel,
                    DNCNumberModel,
                    CustomerModel,
                    QueueModel,
                    OrgSubscriptionModel,
                    OrganizationMemberModel,
                ):
                    await s.execute(delete(model).where(model.organization_id == org_id))
                if uids:
                    for uid in uids:
                        rem = await s.execute(
                            text("SELECT COUNT(*) FROM organization_members WHERE user_id = :u"),
                            {"u": uid},
                        )
                        if rem.scalar_one() == 0:
                            await s.execute(delete(UserModel).where(UserModel.id == uid))
                await s.execute(
                    text("UPDATE users SET selected_organization_id = NULL WHERE selected_organization_id = :o"),
                    {"o": org_id},
                )
                await s.execute(delete(OrganizationModel).where(OrganizationModel.id == org_id))
        await client.engine.dispose()
