"""Real PostgreSQL 17 H1 Tenant Isolation & Non-Superuser RLS Gate Tests."""

import os
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import create_async_engine

from api.db.base_client import BaseDBClient, reset_db_rls_context, set_db_rls_context
from api.utils.tenant_isolation import (
    assert_tenant_s3_key,
    tenant_freeswitch_context,
    tenant_redis_key,
    tenant_s3_key,
)


def _pg_app_url() -> str | None:
    url = os.getenv("CALLPILOT_PG_APP_TEST_URL") or os.getenv("DATABASE_URL", "")
    if url.startswith("postgresql"):
        return url
    return None


@pytest.mark.asyncio
async def test_1_every_tenant_table_has_force_rls_and_policy_on_pg17():
    """Fail if ANY table with organization_id (or child tenant table) lacks FORCE RLS or policy."""
    pg_url = _pg_app_url()
    if not pg_url:
        pytest.skip("PostgreSQL URL not set (set CALLPILOT_PG_APP_TEST_URL for live PG17 gate)")

    engine = create_async_engine(pg_url)
    try:
        async with engine.connect() as conn:
            missing_rls = (
                await conn.execute(
                    text(
                        """
                        SELECT c.table_name
                        FROM information_schema.columns c
                        JOIN pg_class pg ON pg.relname = c.table_name
                          AND pg.relnamespace = 'public'::regnamespace
                        WHERE c.table_schema = 'public'
                          AND c.column_name = 'organization_id'
                          AND (NOT pg.relrowsecurity OR NOT pg.relforcerowsecurity)
                        ORDER BY c.table_name
                        """
                    )
                )
            ).scalars().all()
            assert list(missing_rls) == [], f"Tenant tables missing FORCE RLS: {missing_rls}"

            child_missing = (
                await conn.execute(
                    text(
                        """
                        SELECT pg.relname
                        FROM pg_class pg
                        JOIN pg_namespace n ON n.oid = pg.relnamespace
                        WHERE n.nspname = 'public'
                          AND pg.relname IN (
                            'workflow_definitions',
                            'workflow_runs',
                            'queued_runs',
                            'telephony_trunks',
                            'embed_sessions',
                            'workflow_builder_run_events',
                            'workflow_run_text_sessions'
                          )
                          AND (NOT pg.relrowsecurity OR NOT pg.relforcerowsecurity)
                        ORDER BY pg.relname
                        """
                    )
                )
            ).scalars().all()
            assert list(child_missing) == [], f"Child tenant tables missing FORCE RLS: {child_missing}"

            bad_policies = (
                await conn.execute(
                    text(
                        """
                        SELECT tablename, policyname, qual
                        FROM pg_policies
                        WHERE schemaname = 'public'
                          AND policyname LIKE 'tenant_isolation_%'
                          AND qual ILIKE '%IS NULL%'
                        """
                    )
                )
            ).fetchall()
            assert list(bad_policies) == [], f"Fail-open IS NULL RLS policies remain: {bad_policies}"
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_2_runtime_db_role_is_non_superuser_and_not_table_owner():
    """Verify runtime connection uses NOSUPERUSER NOBYPASSRLS non-owner role."""
    pg_url = _pg_app_url()
    if not pg_url:
        pytest.skip("PostgreSQL URL not set")

    engine = create_async_engine(pg_url)
    try:
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    text(
                        "SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
                    )
                )
            ).first()
            assert row is not None
            cur_user, is_super, bypass_rls = row
            assert is_super is False, f"App role {cur_user} must NOT be PostgreSQL superuser!"
            assert bypass_rls is False, f"App role {cur_user} must NOT have BYPASSRLS!"

            owners = (
                await conn.execute(
                    text(
                        """
                        SELECT tablename, tableowner
                        FROM pg_tables
                        WHERE schemaname = 'public'
                          AND tablename IN ('workflows', 'customers', 'call_detail_records')
                          AND tableowner = current_user
                        """
                    )
                )
            ).fetchall()
            assert list(owners) == [], f"App role {cur_user} must NOT own tables: {owners}"
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_3_fail_closed_and_cross_tenant_isolation_as_non_superuser():
    """Prove Org A cannot read/write Org B and unset app.current_org_id fails closed across real PG17."""
    pg_url = _pg_app_url()
    if not pg_url:
        pytest.skip("PostgreSQL URL not set")

    engine = create_async_engine(pg_url)
    suffix = uuid.uuid4().hex[:8]
    org_a_id = None
    org_b_id = None

    try:
        # Setup Org A, Org B, and rows in multiple RLS-protected tables via explicit superadmin setting
        async with engine.begin() as conn:
            await conn.execute(text("SELECT set_config('app.is_superadmin', 'true', true)"))
            org_a_id = (
                await conn.execute(
                    text("INSERT INTO organizations (provider_id, name) VALUES (:p, :n) RETURNING id"),
                    {"p": f"h1_org_a_{suffix}", "n": "H1 Org A"},
                )
            ).scalar_one()
            org_b_id = (
                await conn.execute(
                    text("INSERT INTO organizations (provider_id, name) VALUES (:p, :n) RETURNING id"),
                    {"p": f"h1_org_b_{suffix}", "n": "H1 Org B"},
                )
            ).scalar_one()

            await conn.execute(
                text(
                    "INSERT INTO customers (organization_id, phone_e164, name) VALUES (:o, :ph, :n)"
                ),
                {"o": org_a_id, "ph": f"+8801711{org_a_id:06d}"[:14], "n": "Alice A"},
            )
            await conn.execute(
                text(
                    "INSERT INTO customers (organization_id, phone_e164, name) VALUES (:o, :ph, :n)"
                ),
                {"o": org_b_id, "ph": f"+8801811{org_b_id:06d}"[:14], "n": "Bob B"},
            )
            user_id = (
                await conn.execute(
                    text(
                        "INSERT INTO users (provider_id, email) VALUES (:p, :e) RETURNING id"
                    ),
                    {"p": f"h1_u_{suffix}", "e": f"h1_{suffix}@callpilot.ai"},
                )
            ).scalar_one()
            wf_a_id = (
                await conn.execute(
                    text(
                        "INSERT INTO workflows (organization_id, name, status, workflow_definition, template_context_variables, call_disposition_codes, workflow_uuid) "
                        "VALUES (:o, :n, 'active', '{}'::json, '{}'::json, '{}'::json, :u) RETURNING id"
                    ),
                    {"o": org_a_id, "n": f"WF-A-{suffix}", "u": str(uuid.uuid4())},
                )
            ).scalar_one()
            wf_b_id = (
                await conn.execute(
                    text(
                        "INSERT INTO workflows (organization_id, name, status, workflow_definition, template_context_variables, call_disposition_codes, workflow_uuid) "
                        "VALUES (:o, :n, 'active', '{}'::json, '{}'::json, '{}'::json, :u) RETURNING id"
                    ),
                    {"o": org_b_id, "n": f"WF-B-{suffix}", "u": str(uuid.uuid4())},
                )
            ).scalar_one()
            await conn.execute(
                text(
                    "INSERT INTO workflow_runs (name, workflow_id, mode, usage_info, cost_info, initial_context, gathered_context, annotations) "
                    "VALUES (:n, :w, 'voice', '{}'::json, '{}'::json, '{}'::json, '{}'::json, '{}'::json)"
                ),
                {"n": f"Run-B-{suffix}", "w": wf_b_id},
            )
            doc_b_id = (
                await conn.execute(
                    text(
                        "INSERT INTO knowledge_base_documents (document_uuid, organization_id, filename, total_chunks, docling_metadata, custom_metadata, created_by, is_active) "
                        "VALUES (:du, :o, 'b-secret.pdf', 1, '{}'::json, '{}'::json, :u, true) RETURNING id"
                    ),
                    {"du": str(uuid.uuid4()), "o": org_b_id, "u": user_id},
                )
            ).scalar_one()
            await conn.execute(
                text(
                    "INSERT INTO knowledge_base_chunks (document_id, organization_id, chunk_text, chunk_index, chunk_metadata, embedding_model, embedding_dimension) "
                    "VALUES (:d, :o, 'Org B confidential chunk', 0, '{}'::json, 'local', 1536)"
                ),
                {"d": doc_b_id, "o": org_b_id},
            )
            await conn.execute(
                text(
                    "INSERT INTO org_subscriptions (organization_id, plan_code, status) VALUES (:o, 'starter', 'active')"
                ),
                {"o": org_b_id},
            )

        # 1. Fail-closed check: WITHOUT app.current_org_id set, SELECT returns 0 rows on every table
        async with engine.begin() as conn:
            await conn.execute(
                text("SELECT set_config('app.current_org_id', '', true), set_config('app.is_superadmin', 'false', true)")
            )
            cust_cnt = (await conn.execute(text("SELECT count(*) FROM customers"))).scalar_one()
            wf_cnt = (await conn.execute(text("SELECT count(*) FROM workflows"))).scalar_one()
            run_cnt = (await conn.execute(text("SELECT count(*) FROM workflow_runs"))).scalar_one()
            chunk_cnt = (await conn.execute(text("SELECT count(*) FROM knowledge_base_chunks"))).scalar_one()
            sub_cnt = (await conn.execute(text("SELECT count(*) FROM org_subscriptions"))).scalar_one()
            assert cust_cnt == 0
            assert wf_cnt == 0
            assert run_cnt == 0
            assert chunk_cnt == 0
            assert sub_cnt == 0

            # And WRITE without context MUST be rejected by RLS WITH CHECK
            with pytest.raises(ProgrammingError):
                await conn.execute(
                    text(
                        "INSERT INTO customers (organization_id, phone_e164, name) VALUES (:o, '+8801700999888', 'Blocked')"
                    ),
                    {"o": org_a_id},
                )

        # 2. Tenant A session check: sees ONLY Org A, CANNOT read, update, or insert Org B (including child tables & chunks)
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    "SELECT set_config('app.current_org_id', :oid, true), set_config('app.is_superadmin', 'false', true)"
                ),
                {"oid": str(org_a_id)},
            )
            cust_names = (await conn.execute(text("SELECT name FROM customers"))).scalars().all()
            assert list(cust_names) == ["Alice A"]

            wf_names = (await conn.execute(text("SELECT name FROM workflows"))).scalars().all()
            assert f"WF-A-{suffix}" in wf_names
            assert f"WF-B-{suffix}" not in wf_names

            runs_b = (
                await conn.execute(
                    text("SELECT count(*) FROM workflow_runs WHERE workflow_id = :wb"),
                    {"wb": wf_b_id},
                )
            ).scalar_one()
            assert runs_b == 0

            chunks_b = (
                await conn.execute(
                    text("SELECT count(*) FROM knowledge_base_chunks WHERE organization_id = :b"),
                    {"b": org_b_id},
                )
            ).scalar_one()
            assert chunks_b == 0

            upd = await conn.execute(
                text("UPDATE customers SET name = 'Hacked B' WHERE organization_id = :b"),
                {"b": org_b_id},
            )
            assert upd.rowcount == 0

            with pytest.raises(ProgrammingError):
                await conn.execute(
                    text(
                        "INSERT INTO customers (organization_id, phone_e164, name) VALUES (:b, '+8801900111222', 'CrossInsert')"
                    ),
                    {"b": org_b_id},
                )

        # 3. Verify BaseDBClient ContextVar propagation & fail-closed default with legacy async_session()
        client = BaseDBClient(database_url=pg_url)
        try:
            async with client.async_session() as s:
                assert (await s.execute(text("SELECT count(*) FROM customers"))).scalar_one() == 0

            tokens = set_db_rls_context(org_a_id)
            try:
                async with client.async_session() as s:
                    rows = (await s.execute(text("SELECT name FROM customers"))).scalars().all()
                    assert list(rows) == ["Alice A"]
            finally:
                reset_db_rls_context(tokens)
        finally:
            await client.engine.dispose()
    finally:
        if org_a_id or org_b_id:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT set_config('app.is_superadmin', 'true', true)"))
                for oid in (org_a_id, org_b_id):
                    if oid:
                        await conn.execute(
                            text(
                                "DELETE FROM workflow_runs WHERE workflow_id IN (SELECT id FROM workflows WHERE organization_id = :oid)"
                            ),
                            {"oid": oid},
                        )
                        await conn.execute(
                            text("DELETE FROM workflows WHERE organization_id = :oid"), {"oid": oid}
                        )
                        await conn.execute(
                            text("DELETE FROM knowledge_base_chunks WHERE organization_id = :oid"),
                            {"oid": oid},
                        )
                        await conn.execute(
                            text("DELETE FROM knowledge_base_documents WHERE organization_id = :oid"),
                            {"oid": oid},
                        )
                        await conn.execute(
                            text("DELETE FROM org_subscriptions WHERE organization_id = :oid"),
                            {"oid": oid},
                        )
                        await conn.execute(
                            text("DELETE FROM customers WHERE organization_id = :oid"),
                            {"oid": oid},
                        )
                        await conn.execute(
                            text("DELETE FROM organizations WHERE id = :oid"), {"oid": oid}
                        )
                await conn.execute(
                    text("DELETE FROM users WHERE provider_id = :p"), {"p": f"h1_u_{suffix}"}
                )
        await engine.dispose()


def test_4_redis_minio_and_freeswitch_namespace_isolation():
    """Verify non-DB stores reject path traversal and cross-tenant keys."""
    assert tenant_redis_key(12, "cc", "queue") == "callpilot:org:12:cc:queue"
    with pytest.raises(ValueError):
        tenant_redis_key(12, "bad:key")
    with pytest.raises(ValueError):
        tenant_redis_key(0, "cc")

    key = tenant_s3_key(12, "recordings", "call-1.wav")
    assert key == "12/recordings/call-1.wav"
    assert assert_tenant_s3_key(12, key) == key
    with pytest.raises(ValueError):
        tenant_s3_key(12, "../13/secret.wav")
    with pytest.raises(ValueError):
        assert_tenant_s3_key(12, "13/recordings/call-1.wav")

    assert tenant_freeswitch_context(12) == "callpilot_org_12"
