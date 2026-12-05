"""Bangladesh SaaS Billing: BDT/USD plans, Mushak-6.3 VAT math, SSLCommerz & bKash webhook verification."""

import hashlib
import hmac
from dataclasses import dataclass

BD_VAT_RATE = 0.15


@dataclass(frozen=True)
class SubscriptionPlan:
    code: str
    name: str
    price_bdt: int
    price_usd: int
    included_minutes: int
    max_seats: int
    max_concurrency: int


PLANS: dict[str, SubscriptionPlan] = {
    "starter": SubscriptionPlan("starter", "Starter", 14900, 125, 2000, 5, 10),
    "growth": SubscriptionPlan("growth", "Growth", 39900, 335, 8000, 20, 30),
    "enterprise": SubscriptionPlan("enterprise", "Enterprise", 119000, 995, 30000, 100, 100),
}


def compute_bdt_invoice(subtotal_bdt: int, *, vat_rate: float = BD_VAT_RATE) -> dict[str, int]:
    vat_bdt = round(subtotal_bdt * vat_rate)
    return {
        "subtotal_bdt": subtotal_bdt,
        "vat_bdt": vat_bdt,
        "total_bdt": subtotal_bdt + vat_bdt,
    }


def sign_sslcommerz_payload(payload: dict[str, str], store_passwd: str) -> str:
    """Compute SSLCommerz IPN MD5 verify_sign over sorted verify_key fields + md5(store_passwd)."""
    keys = [k.strip() for k in payload.get("verify_key", "").split(",") if k.strip()]
    ordered = sorted(set(keys))
    parts = [f"{k}={payload.get(k, '')}" for k in ordered]
    passwd_md5 = hashlib.md5(store_passwd.encode("utf-8")).hexdigest()
    parts.append(f"store_passwd={passwd_md5}")
    return hashlib.md5("&".join(parts).encode("utf-8")).hexdigest()


def verify_sslcommerz_signature(payload: dict[str, str], store_passwd: str) -> bool:
    provided = payload.get("verify_sign", "")
    if not provided or not store_passwd:
        return False
    expected = sign_sslcommerz_payload(payload, store_passwd)
    return hmac.compare_digest(provided.lower(), expected.lower())


def verify_bkash_webhook(raw_body: bytes, signature_hex: str, app_secret: str) -> bool:
    if not signature_hex or not app_secret:
        return False
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature_hex.lower(), expected.lower())


def check_local_quota(
    minutes_used: int,
    plan_code: str,
    status: str,
    *,
    included_minutes_override: int | None = None,
) -> tuple[bool, str]:
    if status in {"suspended", "canceled"}:
        return False, f"Subscription is {status}"
    included = included_minutes_override
    if included is None:
        plan = PLANS.get(plan_code)
        if plan is None:
            return False, "Unknown plan"
        included = plan.included_minutes
    if minutes_used >= included:
        return False, "Monthly included minutes exhausted"
    return True, "ok"
