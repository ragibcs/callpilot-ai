"""Post-call Bangla/English/Banglish Intelligence (MIT Aiva-main port) + BTRC 180d Retention & CDR CSV."""

import csv
import io
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

MIN_BTRC_RETENTION_DAYS = 180
DHAKA_TZ = ZoneInfo("Asia/Dhaka")


@dataclass(frozen=True)
class CallInsight:
    summary: str
    sentiment: str
    outcome: str
    action_items: list[str]
    dnd_requested: bool


def compute_retention_until(
    ended_at: datetime | None = None, *, retention_days: int = MIN_BTRC_RETENTION_DAYS
) -> datetime:
    """Enforce mandatory >= 180-day BTRC call recording & CDR retention lock."""
    if retention_days < MIN_BTRC_RETENTION_DAYS:
        raise ValueError(
            f"BTRC retention lock requires at least {MIN_BTRC_RETENTION_DAYS} days"
        )
    base = ended_at or datetime.now(UTC)
    return base + timedelta(days=retention_days)


def extract_call_insights(transcript: list[dict[str, str]]) -> CallInsight:
    """Extract structured summary, sentiment, outcome, action items & DND opt-out from Bangla/EN/Banglish transcript."""
    full_text = " ".join(turn.get("text", "") for turn in transcript).strip()
    lower = full_text.lower()

    dnd_markers = ("ar call diben na", "আর কল দেবেন না", "do not disturb", "dnd", "stop calling")
    dnd_requested = any(m in lower or m in full_text for m in dnd_markers)

    neg_markers = ("fail", "ব্যর্থ", "lost", "block", "angry", "refund", "সমস্যা")
    pos_markers = ("thank", "ধন্যবাদ", "resolved", "confirmed", "great")

    if any(m in lower or m in full_text for m in neg_markers):
        sentiment = "negative"
    elif any(m in lower or m in full_text for m in pos_markers):
        sentiment = "positive"
    else:
        sentiment = "neutral"

    action_items: list[str] = []
    if dnd_requested:
        outcome = "dnd_opt_out"
        action_items.append("Add caller to organization DND registry")
    elif "refund" in lower or "ব্যর্থ" in full_text:
        outcome = "escalated_ticket"
        action_items.append("Follow up on failed transaction refund ticket")
    elif "appointment" in lower or "অ্যাপয়েন্টমেন্ট" in full_text:
        outcome = "appointment_booked"
    else:
        outcome = "resolved"

    summary = (
        f"Call analyzed ({len(transcript)} turns, sentiment={sentiment}, outcome={outcome}). "
        + (full_text[:180] if full_text else "No spoken transcript captured.")
    )
    return CallInsight(
        summary=summary,
        sentiment=sentiment,
        outcome=outcome,
        action_items=action_items,
        dnd_requested=dnd_requested,
    )


def format_btrc_cdr_csv(records: list[dict[str, Any]]) -> str:
    """Format CDR rows into a BTRC-ready CSV with Asia/Dhaka timestamps."""
    buf = io.StringIO()
    fieldnames = [
        "call_uuid",
        "direction",
        "caller_e164",
        "callee_e164",
        "handler_type",
        "duration_seconds",
        "started_at_dhaka",
        "retention_until_dhaka",
        "disclosure_played",
        "outcome",
        "sentiment",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for r in records:
        started = r.get("started_at")
        retention = r.get("retention_until")
        started_str = (
            started.astimezone(DHAKA_TZ).isoformat()
            if isinstance(started, datetime)
            else str(started or "")
        )
        retention_str = (
            retention.astimezone(DHAKA_TZ).isoformat()
            if isinstance(retention, datetime)
            else str(retention or "")
        )
        writer.writerow(
            {
                "call_uuid": r.get("call_uuid", ""),
                "direction": r.get("direction", ""),
                "caller_e164": r.get("caller_e164", ""),
                "callee_e164": r.get("callee_e164", ""),
                "handler_type": r.get("handler_type", ""),
                "duration_seconds": r.get("duration_seconds", 0),
                "started_at_dhaka": started_str,
                "retention_until_dhaka": retention_str,
                "disclosure_played": r.get("disclosure_played", True),
                "outcome": r.get("outcome", ""),
                "sentiment": r.get("sentiment", ""),
            }
        )
    return buf.getvalue()
