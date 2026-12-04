"""CallPilot Phase 3: Human Contact Center tables (agent_states, queues, queue_agents, dispositions, call_wrap_ups) + RLS.

Revision ID: c3c03f2e3a03
Revises: c2b02f1e2a02
Create Date: 2026-12-05 02:46:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3c03f2e3a03"
down_revision: Union[str, Sequence[str], None] = "c2b02f1e2a02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RLS_TABLES = (
    "agent_states",
    "queues",
    "queue_agents",
    "dispositions",
    "call_wrap_ups",
)


def upgrade() -> None:
    op.create_table(
        "agent_states",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'LOGGED_OUT'")),
        sa.Column("reason", sa.String(length=64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("organization_id", "user_id", name="uq_agent_state_org_user"),
    )
    op.create_index("ix_agent_states_organization_id", "agent_states", ["organization_id"])

    op.create_table(
        "queues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("strategy", sa.String(length=48), nullable=False, server_default=sa.text("'LONGEST_IDLE_AGENT'")),
        sa.Column("sla_seconds", sa.Integer(), nullable=False, server_default=sa.text("30")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("organization_id", "name", name="uq_queues_org_name"),
    )
    op.create_index("ix_queues_organization_id", "queues", ["organization_id"])

    op.create_table(
        "queue_agents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("queue_id", sa.Integer(), sa.ForeignKey("queues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tier_level", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("tier_position", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.UniqueConstraint("queue_id", "user_id", name="uq_queue_agents_queue_user"),
    )
    op.create_index("ix_queue_agents_organization_id", "queue_agents", ["organization_id"])

    op.create_table(
        "dispositions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=128), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.UniqueConstraint("organization_id", "code", name="uq_dispositions_org_code"),
    )
    op.create_index("ix_dispositions_organization_id", "dispositions", ["organization_id"])

    op.create_table(
        "call_wrap_ups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("call_uuid", sa.String(length=128), nullable=False),
        sa.Column("agent_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("disposition_code", sa.String(length=64), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("ai_draft_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_call_wrap_ups_organization_id", "call_wrap_ups", ["organization_id"])
    op.create_index("ix_call_wrap_ups_call_uuid", "call_wrap_ups", ["call_uuid"])

    for tbl in RLS_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation_{tbl} ON {tbl}
            USING (
                current_setting('app.is_superadmin', true) = 'true'
                OR NULLIF(current_setting('app.current_org_id', true), '') IS NULL
                OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::integer
            )
            WITH CHECK (
                current_setting('app.is_superadmin', true) = 'true'
                OR NULLIF(current_setting('app.current_org_id', true), '') IS NULL
                OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::integer
            );
            """
        )


def downgrade() -> None:
    for tbl in RLS_TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{tbl} ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")
    for tbl in reversed(RLS_TABLES):
        op.drop_table(tbl)
