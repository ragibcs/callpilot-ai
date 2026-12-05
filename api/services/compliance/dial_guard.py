"""Server-side DND, PDPA 2026 Consent, Calling-Hours & Quota Dial Guard (NO BYPASS)."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from api.enums import OrganizationConfigurationKey
from api.services.billing.bd_gateways import check_local_quota
from api.utils.phone import normalize_phone_e164

DHAKA_TZ = ZoneInfo("Asia/Dhaka")
DEFAULT_CALLING_START_HOUR = 9
DEFAULT_CALLING_END_HOUR = 20
DEFAULT_CALLING_TIMEZONE = "Asia/Dhaka"


@dataclass(frozen=True)
class CallingWindowConfig:
    start_hour: int = DEFAULT_CALLING_START_HOUR
    end_hour: int = DEFAULT_CALLING_END_HOUR
    timezone_name: str = DEFAULT_CALLING_TIMEZONE

    def __post_init__(self) -> None:
        if not (0 <= int(self.start_hour) < int(self.end_hour) <= 24):
            raise ValueError("Calling window must satisfy 0 <= start_hour < end_hour <= 24")
        ZoneInfo(self.timezone_name)


class OutboundComplianceError(ValueError):
    """Raised when an outbound dial violates DND, consent, hours, phone format, or quota."""

    def __init__(
        self,
        message: str,
        *,
        reason: str,
        http_status: int = 403,
        phone_e164: str | None = None,
    ) -> None:
        super().__init__(message)
        self.reason = reason
        self.http_status = http_status
        self.phone_e164 = phone_e164

    def to_http_exception(self) -> HTTPException:
        return HTTPException(status_code=self.http_status, detail=str(self))


class OutboundDeferredError(OutboundComplianceError):
    """Raised in batch campaign dispatch when a contact is outside org calling hours."""

    def __init__(
        self,
        message: str,
        *,
        next_window_utc: datetime,
        phone_e164: str | None = None,
    ) -> None:
        super().__init__(
            message,
            reason="outside_calling_hours",
            http_status=403,
            phone_e164=phone_e164,
        )
        self.next_window_utc = next_window_utc


@dataclass(frozen=True)
class DialCheckResult:
    phone_e164: str | None
    allowed: bool
    reason: str


@dataclass(frozen=True)
class CampaignPreflightReport:
    total_rows: int
    eligible_phones: list[str]
    invalid_count: int
    dnd_excluded_count: int
    missing_consent_count: int
    outside_hours: bool


def is_within_calling_hours(
    now_utc: datetime | None = None,
    *,
    start_hour: int = DEFAULT_CALLING_START_HOUR,
    end_hour: int = DEFAULT_CALLING_END_HOUR,
    timezone_name: str = DEFAULT_CALLING_TIMEZONE,
) -> bool:
    tz = ZoneInfo(timezone_name)
    local_now = (now_utc or datetime.now(tz)).astimezone(tz)
    return start_hour <= local_now.hour < end_hour


def compute_next_calling_window_utc(
    now_utc: datetime | None = None,
    *,
    start_hour: int = DEFAULT_CALLING_START_HOUR,
    end_hour: int = DEFAULT_CALLING_END_HOUR,
    timezone_name: str = DEFAULT_CALLING_TIMEZONE,
) -> datetime:
    """Compute the UTC timestamp for the next open calling window start."""
    tz = ZoneInfo(timezone_name)
    ref_utc = now_utc or datetime.now(UTC)
    if ref_utc.tzinfo is None:
        ref_utc = ref_utc.replace(tzinfo=UTC)
    local_now = ref_utc.astimezone(tz)

    if start_hour <= local_now.hour < end_hour:
        return ref_utc.astimezone(UTC)

    target_date = local_now.date() if local_now.hour < start_hour else (local_now + timedelta(days=1)).date()
    next_local = datetime(
        target_date.year,
        target_date.month,
        target_date.day,
        start_hour,
        0,
        0,
        tzinfo=tz,
    )
    return next_local.astimezone(UTC)


def check_outbound_dial_allowed(
    *,
    raw_phone: str,
    dnd_set: set[str],
    consented_set: set[str],
    now_utc: datetime | None = None,
    start_hour: int = DEFAULT_CALLING_START_HOUR,
    end_hour: int = DEFAULT_CALLING_END_HOUR,
    timezone_name: str = DEFAULT_CALLING_TIMEZONE,
) -> DialCheckResult:
    """Enforce E.164, DND, explicit consent, and calling hours before ANY outbound dial."""
    try:
        phone_e164 = normalize_phone_e164(raw_phone)
    except ValueError:
        return DialCheckResult(phone_e164=None, allowed=False, reason="invalid_phone")

    if phone_e164 in dnd_set:
        return DialCheckResult(phone_e164=phone_e164, allowed=False, reason="dnd_blocked")

    if phone_e164 not in consented_set:
        return DialCheckResult(phone_e164=phone_e164, allowed=False, reason="missing_consent")

    if not is_within_calling_hours(
        now_utc, start_hour=start_hour, end_hour=end_hour, timezone_name=timezone_name
    ):
        return DialCheckResult(phone_e164=phone_e164, allowed=False, reason="outside_calling_hours")

    return DialCheckResult(phone_e164=phone_e164, allowed=True, reason="ok")


def preflight_campaign_contacts(
    raw_phones: list[str],
    *,
    dnd_set: set[str],
    consented_set: set[str],
    now_utc: datetime | None = None,
    start_hour: int = DEFAULT_CALLING_START_HOUR,
    end_hour: int = DEFAULT_CALLING_END_HOUR,
    timezone_name: str = DEFAULT_CALLING_TIMEZONE,
) -> CampaignPreflightReport:
    """Validate an uploaded CSV/Excel campaign batch server-side before dialing."""
    eligible: list[str] = []
    invalid = 0
    dnd_excluded = 0
    missing_consent = 0
    within_hours = is_within_calling_hours(
        now_utc, start_hour=start_hour, end_hour=end_hour, timezone_name=timezone_name
    )

    for raw in raw_phones:
        try:
            e164 = normalize_phone_e164(raw)
        except ValueError:
            invalid += 1
            continue
        if e164 in dnd_set:
            dnd_excluded += 1
            continue
        if e164 not in consented_set:
            missing_consent += 1
            continue
        eligible.append(e164)

    return CampaignPreflightReport(
        total_rows=len(raw_phones),
        eligible_phones=eligible,
        invalid_count=invalid,
        dnd_excluded_count=dnd_excluded,
        missing_consent_count=missing_consent,
        outside_hours=not within_hours,
    )


def parse_calling_window_config(raw: Any) -> CallingWindowConfig:
    if not isinstance(raw, dict):
        return CallingWindowConfig()
    start_hour = int(raw.get("start_hour", DEFAULT_CALLING_START_HOUR))
    end_hour = int(raw.get("end_hour", DEFAULT_CALLING_END_HOUR))
    timezone_name = str(raw.get("timezone") or raw.get("timezone_name") or DEFAULT_CALLING_TIMEZONE)
    return CallingWindowConfig(
        start_hour=start_hour,
        end_hour=end_hour,
        timezone_name=timezone_name,
    )


async def get_org_calling_window(organization_id: int, *, db: Any = None) -> CallingWindowConfig:
    if db is None:
        from api.db import db_client as default_db

        db = default_db
    cfg = await db.get_configuration(organization_id, OrganizationConfigurationKey.CALLING_HOURS.value)
    if cfg is None or cfg.value is None:
        return CallingWindowConfig()
    try:
        return parse_calling_window_config(cfg.value)
    except ValueError:
        return CallingWindowConfig()


async def enforce_outbound_compliance(
    organization_id: int,
    raw_phone: str,
    *,
    allow_defer: bool = False,
    now_utc: datetime | None = None,
    db: Any = None,
) -> str:
    """Single server-side outbound compliance & quota gate across all dial paths."""
    if db is None:
        from api.db import db_client as default_db

        db = default_db

    try:
        phone_e164 = normalize_phone_e164(raw_phone)
    except ValueError as exc:
        raise OutboundComplianceError(
            f"Outbound dial blocked by compliance gate (invalid_phone) for {raw_phone}",
            reason="invalid_phone",
            http_status=422,
        ) from exc

    dnd_set = await db.get_active_dnd_set(organization_id)
    if phone_e164 in dnd_set:
        raise OutboundComplianceError(
            f"Outbound dial blocked by compliance gate (dnd_blocked) for {phone_e164}",
            reason="dnd_blocked",
            http_status=403,
            phone_e164=phone_e164,
        )

    consented_set = await db.get_consented_phone_set(organization_id)
    if phone_e164 not in consented_set:
        raise OutboundComplianceError(
            f"Outbound dial blocked by compliance gate (missing_consent) for {phone_e164}",
            reason="missing_consent",
            http_status=403,
            phone_e164=phone_e164,
        )

    window = await get_org_calling_window(organization_id, db=db)
    if not is_within_calling_hours(
        now_utc,
        start_hour=window.start_hour,
        end_hour=window.end_hour,
        timezone_name=window.timezone_name,
    ):
        next_utc = compute_next_calling_window_utc(
            now_utc,
            start_hour=window.start_hour,
            end_hour=window.end_hour,
            timezone_name=window.timezone_name,
        )
        if allow_defer:
            raise OutboundDeferredError(
                f"Outbound dial deferred outside calling hours until {next_utc.isoformat()} for {phone_e164}",
                next_window_utc=next_utc,
                phone_e164=phone_e164,
            )
        raise OutboundComplianceError(
            f"Outbound dial blocked by compliance gate (outside_calling_hours; next_window_utc={next_utc.isoformat()}) for {phone_e164}",
            reason="outside_calling_hours",
            http_status=403,
            phone_e164=phone_e164,
        )

    sub = await db.get_org_subscription(organization_id)
    if sub is None:
        raise OutboundComplianceError(
            "Outbound dial blocked by local quota (missing_subscription: active subscription required)",
            reason="missing_subscription",
            http_status=402,
            phone_e164=phone_e164,
        )
    included_override = None
    if callable(getattr(db, "get_subscription_plan", None)):
        try:
            plan_row = await db.get_subscription_plan(sub.plan_code)
            if plan_row is not None:
                included_override = int(plan_row.included_minutes)
        except Exception:
            pass
    quota_ok, quota_reason = check_local_quota(
        minutes_used=int(sub.minutes_used or 0),
        plan_code=sub.plan_code,
        status=getattr(sub, "status", "active"),
        included_minutes_override=included_override,
    )
    if not quota_ok:
        raise OutboundComplianceError(
            f"Outbound dial blocked by local quota ({quota_reason})",
            reason=quota_reason,
            http_status=402,
            phone_e164=phone_e164,
        )

    return phone_e164
