"""Server-side DND, PDPA 2026 Consent & Asia/Dhaka Calling-Hours Dial Guard (NO BYPASS)."""

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from api.utils.phone import normalize_phone_e164

DHAKA_TZ = ZoneInfo("Asia/Dhaka")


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
    start_hour: int = 9,
    end_hour: int = 20,
    timezone_name: str = "Asia/Dhaka",
) -> bool:
    tz = ZoneInfo(timezone_name)
    local_now = (now_utc or datetime.now(tz)).astimezone(tz)
    return start_hour <= local_now.hour < end_hour


def check_outbound_dial_allowed(
    *,
    raw_phone: str,
    dnd_set: set[str],
    consented_set: set[str],
    now_utc: datetime | None = None,
    start_hour: int = 9,
    end_hour: int = 20,
    timezone_name: str = "Asia/Dhaka",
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
    start_hour: int = 9,
    end_hour: int = 20,
    timezone_name: str = "Asia/Dhaka",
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
