"""CallPilot Phase 2: Multi-tenant BD IPTSP SIP Trunks & DIDs with Postgres RLS.

Revision ID: c2b02f1e2a02
Revises: c1a01f0e1a01
Create Date: 2026-12-05 02:42:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c2b02f1e2a02"
down_revision: Union[str, Sequence[str], None] = "c1a01f0e1a01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RLS_TABLES = ("iptsp_trunks", "tenant_dids")


def upgrade() -> None:
    op.create_table(
        "iptsp_trunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("sip_host", sa.String(length=255), nullable=False),
        sa.Column("sip_port", sa.Integer(), nullable=False, server_default=sa.text("5060")),
        sa.Column("transport", sa.String(length=16), nullable=False, server_default=sa.text("'udp'")),
        sa.Column("auth_username", sa.String(length=128), nullable=True),
        sa.Column("encrypted_password", sa.Text(), nullable=True),
        sa.Column("outbound_clid_e164", sa.String(length=32), nullable=True),
        sa.Column("max_channels", sa.Integer(), nullable=False, server_default=sa.text("10")),
        sa.Column("registration_status", sa.String(length=32), nullable=False, server_default=sa.text("'UNREGISTERED'")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_iptsp_trunks_organization_id", "iptsp_trunks", ["organization_id"])

    op.create_table(
        "tenant_dids",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "trunk_id",
            sa.Integer(),
            sa.ForeignKey("iptsp_trunks.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("phone_e164", sa.String(length=32), nullable=False, unique=True),
        sa.Column("route_type", sa.String(length=32), nullable=False, server_default=sa.text("'AI_AGENT'")),
        sa.Column("route_target_id", sa.String(length=128), nullable=True),
        sa.Column("default_language", sa.String(length=32), nullable=False, server_default=sa.text("'bn-BD'")),
        sa.Column("recording_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("disclosure_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_tenant_dids_organization_id", "tenant_dids", ["organization_id"])
    op.create_index("ix_tenant_dids_phone_e164", "tenant_dids", ["phone_e164"], unique=True)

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
    op.drop_table("tenant_dids")
    op.drop_table("iptsp_trunks")
