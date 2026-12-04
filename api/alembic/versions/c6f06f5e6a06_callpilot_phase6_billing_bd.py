"""CallPilot Phase 6: Native SaaS Billing (BDT/USD plans, SSLCommerz/bKash, Mushak invoices) + RLS.

Revision ID: c6f06f5e6a06
Revises: c5e05f4e5a05
Create Date: 2026-12-05 02:58:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c6f06f5e6a06"
down_revision: Union[str, Sequence[str], None] = "c5e05f4e5a05"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RLS_TABLES = ("org_subscriptions", "payment_transactions", "invoices")


def upgrade() -> None:
    op.create_table(
        "subscription_plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("price_bdt", sa.Integer(), nullable=False),
        sa.Column("price_usd", sa.Integer(), nullable=False),
        sa.Column("included_minutes", sa.Integer(), nullable=False),
        sa.Column("max_seats", sa.Integer(), nullable=False),
        sa.Column("max_concurrency", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )

    op.create_table(
        "org_subscriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("plan_code", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'trialing'")),
        sa.Column("gateway", sa.String(length=32), nullable=True),
        sa.Column("encrypted_agreement_id", sa.Text(), nullable=True),
        sa.Column("minutes_used", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_org_subscriptions_organization_id", "org_subscriptions", ["organization_id"])

    op.create_table(
        "payment_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("gateway", sa.String(length=32), nullable=False),
        sa.Column("external_tx_id", sa.String(length=128), nullable=False, unique=True),
        sa.Column("amount_bdt", sa.Integer(), nullable=False),
        sa.Column("vat_bdt", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_payment_transactions_organization_id", "payment_transactions", ["organization_id"])

    op.create_table(
        "invoices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invoice_number", sa.String(length=64), nullable=False, unique=True),
        sa.Column("mushak_bin", sa.String(length=64), nullable=True),
        sa.Column("subtotal_bdt", sa.Integer(), nullable=False),
        sa.Column("vat_bdt", sa.Integer(), nullable=False),
        sa.Column("total_bdt", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'PAID'")),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_invoices_organization_id", "invoices", ["organization_id"])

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
    op.drop_table("invoices")
    op.drop_table("payment_transactions")
    op.drop_table("org_subscriptions")
    op.drop_table("subscription_plans")
