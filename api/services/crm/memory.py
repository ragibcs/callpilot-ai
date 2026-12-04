"""Returning-caller memory builder ported from MIT Aiva-main/lib/callerMemory.ts."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CallerMemoryContext:
    phone_e164: str
    customer_name: str | None
    language_pref: str
    open_ticket_count: int
    recent_summary: str | None
    prompt_snippet: str


def build_caller_memory(
    *,
    phone_e164: str,
    customer: dict[str, Any] | None,
    open_tickets: list[dict[str, Any]] | None = None,
    recent_calls: list[dict[str, Any]] | None = None,
) -> CallerMemoryContext:
    tickets = open_tickets or []
    calls = recent_calls or []
    name = customer.get("name") if customer else None
    lang = (customer.get("language_pref") if customer else None) or "bn-BD"
    last_summary = calls[0].get("summary") if calls else None

    parts: list[str] = []
    if name:
        parts.append(f"Returning caller: {name} ({phone_e164}).")
    else:
        parts.append(f"Caller phone: {phone_e164}.")
    parts.append(f"Preferred language: {lang}.")
    if tickets:
        parts.append(f"Open support tickets: {len(tickets)} (latest: {tickets[0].get('subject', 'N/A')}).")
    if last_summary:
        parts.append(f"Previous call summary: {last_summary}")

    return CallerMemoryContext(
        phone_e164=phone_e164,
        customer_name=name,
        language_pref=lang,
        open_ticket_count=len(tickets),
        recent_summary=last_summary,
        prompt_snippet=" ".join(parts),
    )
