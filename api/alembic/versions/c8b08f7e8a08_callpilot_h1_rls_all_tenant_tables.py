"""CallPilot H1: Extend fail-closed RLS + FORCE ROW LEVEL SECURITY to all remaining tenant tables

Revision ID: c8b08f7e8a08
Revises: c7a07f6e7a07
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op

revision: str = "c8b08f7e8a08"
down_revision: Union[str, Sequence[str], None] = "c7a07f6e7a07"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DIRECT_ORG_TABLES = (
    "agent_triggers",
    "embed_tokens",
    "external_credentials",
    "folders",
    "integrations",
    "knowledge_base_chunks",
    "model_configurations",
    "organization_configurations",
    "organization_usage_cycles",
    "organization_users",
    "provider_connections",
    "telephony_configurations",
    "telephony_phone_numbers",
    "tool_mutation_receipts",
    "tools",
    "webhook_deliveries",
    "workflow_builder_runs",
    "workflow_recordings",
)

CHILD_TENANT_POLICIES: tuple[tuple[str, str], ...] = (
    (
        "workflow_definitions",
        "EXISTS (SELECT 1 FROM workflows w WHERE w.id = workflow_id AND w.organization_id::text = current_setting('app.current_org_id', true))",
    ),
    (
        "workflow_runs",
        "EXISTS (SELECT 1 FROM workflows w WHERE w.id = workflow_id AND w.organization_id::text = current_setting('app.current_org_id', true))",
    ),
    (
        "queued_runs",
        "EXISTS (SELECT 1 FROM campaigns c WHERE c.id = campaign_id AND c.organization_id::text = current_setting('app.current_org_id', true))",
    ),
    (
        "telephony_trunks",
        "EXISTS (SELECT 1 FROM telephony_configurations tc WHERE tc.id = telephony_configuration_id AND tc.organization_id::text = current_setting('app.current_org_id', true))",
    ),
    (
        "embed_sessions",
        "EXISTS (SELECT 1 FROM embed_tokens et WHERE et.id = embed_token_id AND et.organization_id::text = current_setting('app.current_org_id', true))",
    ),
    (
        "workflow_builder_run_events",
        "EXISTS (SELECT 1 FROM workflow_builder_runs wbr WHERE wbr.id = run_id AND wbr.organization_id::text = current_setting('app.current_org_id', true))",
    ),
    (
        "workflow_run_text_sessions",
        "EXISTS (SELECT 1 FROM workflow_runs wr JOIN workflows w ON w.id = wr.workflow_id WHERE wr.id = workflow_run_id AND w.organization_id::text = current_setting('app.current_org_id', true))",
    ),
)


def upgrade() -> None:
    for tbl in DIRECT_ORG_TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation_{tbl} ON {tbl}
            USING (
                organization_id::text = current_setting('app.current_org_id', true)
                OR current_setting('app.is_superadmin', true) = 'true'
            )
            WITH CHECK (
                organization_id::text = current_setting('app.current_org_id', true)
                OR current_setting('app.is_superadmin', true) = 'true'
            );
            """
        )

    for tbl, exists_predicate in CHILD_TENANT_POLICIES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation_{tbl} ON {tbl}
            USING (
                ({exists_predicate})
                OR current_setting('app.is_superadmin', true) = 'true'
            )
            WITH CHECK (
                ({exists_predicate})
                OR current_setting('app.is_superadmin', true) = 'true'
            );
            """
        )

    # Ensure least-privilege application role can read/write tables (subject to RLS) and sequences
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'callpilot_app') THEN
                GRANT USAGE ON SCHEMA public TO callpilot_app;
                GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO callpilot_app;
                GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO callpilot_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    for tbl, _ in CHILD_TENANT_POLICIES:
        op.execute(f"ALTER TABLE {tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    for tbl in DIRECT_ORG_TABLES:
        op.execute(f"ALTER TABLE {tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")
