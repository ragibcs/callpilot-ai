"""Local billing stubs replacing legacy external Dograh MPS billing hooks."""

from datetime import timedelta
from typing import Any, Optional

SIGNUP_GRANT_LEASE_STALE_AFTER = timedelta(minutes=1)


def _actor_claim_done(value: Any) -> bool:
    return bool(value)


async def ensure_hosted_mps_billing_account_v2(
    organization_id: int,
    *,
    created_by: Optional[str] = None,
) -> Optional[dict]:
    """External MPS billing is removed in CallPilot AI (uses local subscription_plans/org_subscriptions)."""
    _ = organization_id, created_by
    return None


async def ensure_signup_grant(organization_id: int, *, created_by: str) -> None:
    """External MPS signup grants are removed in CallPilot AI."""
    _ = organization_id, created_by
    return None
