"""CallPilot Phase 5: BTRC-compliant Call Detail Records (180d+ retention lock) & Call Intelligence + RLS.

Revision ID: c5e05f4e5a05
Revises: c4d04f3e4a04
Create Date: 2026-12-05 02:54:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c5e05f4e5a05"
down_revision: Union[str, Sequence[str], None] = "c4d04f3e4a04"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "call_detail_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("call_uuid", sa.String(length=128), nullable=False, unique=True),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("handler_type", sa.String(length=32), nullable=False, server_default=sa.text("'AI_ONLY'")),
        sa.Column("caller_e164", sa.String(length=32), nullable=False),
        sa.Column("callee_e164", sa.String(length=32), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("recording_s3_key", sa.String(length=512), nullable=True),
        sa.Column("disclosure_played", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("retention_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("transcript_json", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("sentiment", sa.String(length=24), nullable=True),
        sa.Column("outcome", sa.String(length=64), nullable=True),
        sa.Column("action_items_json", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_cdr_organization_id", "call_detail_records", ["organization_id"])
    op.create_index("ix_cdr_org_started", "call_detail_records", ["organization_id", "started_at"])

    op.execute("ALTER TABLE call_detail_records ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY tenant_isolation_call_detail_records ON call_detail_records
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
    op.execute("DROP POLICY IF EXISTS tenant_isolation_call_detail_records ON call_detail_records;")
    op.execute("ALTER TABLE call_detail_records DISABLE ROW LEVEL SECURITY;")
    op.drop_table("call_detail_records")
