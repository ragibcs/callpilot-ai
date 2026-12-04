"""CallPilot Phase 1: RBAC organization_members, audit_logs, password_reset_tokens, org onboarding & Postgres RLS.

Revision ID: c1a01f0e1a01
Revises: eac3f1de7658
Create Date: 2026-12-05 02:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c1a01f0e1a01"
down_revision: Union[str, Sequence[str], None] = "eac3f1de7658"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RLS_TABLES = (
    "organization_members",
    "audit_logs",
    "workflows",
    "campaigns",
    "knowledge_base_documents",
    "api_keys",
)


def upgrade() -> None:
    # 1. Organization onboarding & Bangladesh defaults
    op.add_column(
        "organizations",
        sa.Column(
            "public_uuid",
            sa.String(length=36),
            nullable=False,
            server_default=sa.text("gen_random_uuid()::text"),
        ),
    )
    op.create_index(
        "ix_organizations_public_uuid", "organizations", ["public_uuid"], unique=True
    )
    op.add_column("organizations", sa.Column("name", sa.String(length=255), nullable=True))
    op.add_column("organizations", sa.Column("industry", sa.String(length=100), nullable=True))
    op.add_column(
        "organizations",
        sa.Column(
            "timezone",
            sa.String(length=64),
            nullable=False,
            server_default=sa.text("'Asia/Dhaka'"),
        ),
    )
    op.add_column(
        "organizations",
        sa.Column(
            "default_language",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'bn-BD'"),
        ),
    )
    op.add_column(
        "organizations",
        sa.Column("onboarding_completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # 2. organization_members (5-role RBAC)
    op.create_table(
        "organization_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'ORG_ADMIN'"),
        ),
        sa.Column(
            "skills",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'::json"),
        ),
        sa.Column("sip_extension", sa.String(length=32), nullable=True),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "role IN ('SUPER_ADMIN', 'ORG_ADMIN', 'SUPERVISOR', 'AGENT', 'ANALYST')",
            name="ck_organization_members_role",
        ),
        sa.UniqueConstraint("organization_id", "user_id", name="uq_org_member_org_user"),
    )
    op.create_index("ix_organization_members_organization_id", "organization_members", ["organization_id"])
    op.create_index("ix_organization_members_user_id", "organization_members", ["user_id"])
    op.create_index("ix_org_members_org_role", "organization_members", ["organization_id", "role"])

    # 3. audit_logs (immutable compliance trail)
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Integer(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_role", sa.String(length=32), nullable=True),
        sa.Column("action", sa.String(length=128), nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.String(length=128), nullable=True),
        sa.Column(
            "metadata_json",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'::json"),
        ),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_audit_logs_organization_id", "audit_logs", ["organization_id"])
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_org_created", "audit_logs", ["organization_id", "created_at"])

    # 4. password_reset_tokens
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=128), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    op.create_index("ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"], unique=True)

    # 5. PostgreSQL Row-Level Security (RLS) policies on tenant tables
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

    op.drop_table("password_reset_tokens")
    op.drop_table("audit_logs")
    op.drop_table("organization_members")

    op.drop_column("organizations", "onboarding_completed_at")
    op.drop_column("organizations", "default_language")
    op.drop_column("organizations", "timezone")
    op.drop_column("organizations", "industry")
    op.drop_column("organizations", "name")
    op.drop_index("ix_organizations_public_uuid", table_name="organizations")
    op.drop_column("organizations", "public_uuid")
