"""CallPilot hardening: Fail-closed PostgreSQL RLS + FORCE RLS + kb_faq_suggestions

Revision ID: c7a07f6e7a07
Revises: c6f06f5e6a06
Create Date: 2026-12-05
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c7a07f6e7a07"
down_revision: Union[str, Sequence[str], None] = "c6f06f5e6a06"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ALL_TENANT_RLS_TABLES = (
    "organization_members",
    "audit_logs",
    "workflows",
    "campaigns",
    "knowledge_base_documents",
    "api_keys",
    "iptsp_trunks",
    "tenant_dids",
    "agent_states",
    "queues",
    "queue_agents",
    "dispositions",
    "call_wrap_ups",
    "customers",
    "tickets",
    "customer_notes",
    "kb_faqs",
    "kb_faq_suggestions",
    "dnc_numbers",
    "customer_consents",
    "call_detail_records",
    "org_subscriptions",
    "payment_transactions",
    "invoices",
)


def upgrade() -> None:
    op.create_table(
        "kb_faq_suggestions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("suggested_answer", sa.Text(), nullable=False),
        sa.Column("source_call_uuid", sa.String(length=64), nullable=True),
        sa.Column("language", sa.String(length=16), nullable=False, server_default=sa.text("'bn'")),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index(
        "ix_kb_faq_suggestions_organization_id",
        "kb_faq_suggestions",
        ["organization_id"],
    )

    for tbl in ALL_TENANT_RLS_TABLES:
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


def downgrade() -> None:
    for tbl in ALL_TENANT_RLS_TABLES:
        op.execute(f"ALTER TABLE {tbl} NO FORCE ROW LEVEL SECURITY;")
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};")
        if tbl != "kb_faq_suggestions":
            op.execute(
                f"""
                CREATE POLICY tenant_isolation_{tbl} ON {tbl}
                USING (
                    organization_id::text = current_setting('app.current_org_id', true)
                    OR current_setting('app.is_superadmin', true) = 'true'
                    OR NULLIF(current_setting('app.current_org_id', true), '') IS NULL
                )
                WITH CHECK (
                    organization_id::text = current_setting('app.current_org_id', true)
                    OR current_setting('app.is_superadmin', true) = 'true'
                    OR NULLIF(current_setting('app.current_org_id', true), '') IS NULL
                );
                """
            )
    op.drop_index("ix_kb_faq_suggestions_organization_id", table_name="kb_faq_suggestions")
    op.drop_table("kb_faq_suggestions")
