"""CallPilot H4: Seed subscription_plans catalog & add pending-TX columns to payment_transactions

Revision ID: c9d10e1f2a3b
Revises: c8b08f7e8a08
Create Date: 2026-12-05
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c9d10e1f2a3b"
down_revision: Union[str, Sequence[str], None] = "c8b08f7e8a08"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "payment_transactions",
        sa.Column(
            "plan_code",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'starter'"),
        ),
    )
    op.add_column(
        "payment_transactions",
        sa.Column(
            "currency",
            sa.String(length=8),
            nullable=False,
            server_default=sa.text("'BDT'"),
        ),
    )
    op.add_column(
        "payment_transactions",
        sa.Column("gateway_payment_id", sa.String(length=128), nullable=True),
    )
    op.create_index(
        "ix_payment_transactions_gateway_payment_id",
        "payment_transactions",
        ["gateway_payment_id"],
    )

    op.execute(
        """
        INSERT INTO subscription_plans (code, name, price_bdt, price_usd, included_minutes, max_seats, max_concurrency, is_active)
        VALUES
            ('starter', 'Starter', 14900, 125, 2000, 5, 10, true),
            ('growth', 'Growth', 39900, 335, 8000, 20, 30, true),
            ('enterprise', 'Enterprise', 119000, 995, 30000, 100, 100, true)
        ON CONFLICT (code) DO UPDATE SET
            name = EXCLUDED.name,
            price_bdt = EXCLUDED.price_bdt,
            price_usd = EXCLUDED.price_usd,
            included_minutes = EXCLUDED.included_minutes,
            max_seats = EXCLUDED.max_seats,
            max_concurrency = EXCLUDED.max_concurrency,
            is_active = EXCLUDED.is_active;
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'callpilot_app') THEN
                EXECUTE 'GRANT SELECT ON subscription_plans TO callpilot_app';
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.drop_index("ix_payment_transactions_gateway_payment_id", table_name="payment_transactions")
    op.drop_column("payment_transactions", "gateway_payment_id")
    op.drop_column("payment_transactions", "currency")
    op.drop_column("payment_transactions", "plan_code")
