"""Async FreeSWITCH Inbound ESL Event Listener bridging live telephony events to DB & SSE."""

import asyncio
import os
from dataclasses import dataclass
from typing import Callable, Awaitable

from loguru import logger

from api.db import db_client
from api.services.contact_center.event_hub import cc_event_hub


@dataclass(frozen=True)
class ESLEvent:
    event_name: str
    call_uuid: str
    organization_id: int
    headers: dict[str, str]


def parse_esl_event_block(raw_block: str) -> ESLEvent | None:
    """Parse a plain-text FreeSWITCH ESL event frame into a tenant-scoped ESLEvent."""
    headers: dict[str, str] = {}
    for line in raw_block.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        headers[k.strip()] = v.strip()

    event_name = headers.get("Event-Name")
    if not event_name:
        return None
    org_raw = headers.get("variable_callpilot_org_id", "0")
    org_id = int(org_raw) if org_raw.isdigit() else 0
    call_uuid = headers.get("Unique-ID") or headers.get("Channel-Call-UUID") or "unknown"
    return ESLEvent(
        event_name=event_name,
        call_uuid=call_uuid,
        organization_id=org_id,
        headers=headers,
    )


async def handle_esl_event(evt: ESLEvent) -> None:
    """Dispatch parsed FreeSWITCH ESL events to Contact Center SSE & BTRC CDR persistence."""
    if evt.organization_id <= 0:
        return

    if evt.event_name == "CHANNEL_ANSWER":
        cc_event_hub.publish(
            evt.organization_id,
            "call.answered",
            {
                "call_uuid": evt.call_uuid,
                "caller": evt.headers.get("Caller-Caller-ID-Number", ""),
                "callee": evt.headers.get("Caller-Destination-Number", ""),
            },
        )
    elif evt.event_name == "CHANNEL_HANGUP_COMPLETE":
        duration_raw = evt.headers.get("variable_billsec") or evt.headers.get("variable_duration") or "0"
        duration = int(duration_raw) if duration_raw.isdigit() else 0
        caller = evt.headers.get("Caller-Caller-ID-Number") or "+8801700000000"
        callee = evt.headers.get("Caller-Destination-Number") or "+8809612000111"
        direction = "OUTBOUND" if evt.headers.get("Call-Direction") == "outbound" else "INBOUND"
        disclosure = evt.headers.get("variable_callpilot_disclosure_played", "true").lower() == "true"

        await db_client.upsert_cdr(
            evt.organization_id,
            call_uuid=evt.call_uuid,
            direction=direction,
            caller_phone=caller,
            callee_phone=callee,
            duration_seconds=duration,
            recording_s3_key=f"{evt.organization_id}/recordings/{evt.call_uuid}.wav",
            disclosure_played=disclosure,
            outcome=evt.headers.get("Hangup-Cause", "NORMAL_CLEARING").lower(),
        )
        cc_event_hub.publish(
            evt.organization_id,
            "call.ended",
            {"call_uuid": evt.call_uuid, "duration_seconds": duration},
        )


class FreeSWITCHESLEventListener:
    """Long-running reconnectable ESL subscriber for live FreeSWITCH nodes."""

    def __init__(
        self,
        *,
        host: str | None = None,
        port: int | None = None,
        password: str | None = None,
        on_event: Callable[[ESLEvent], Awaitable[None]] = handle_esl_event,
    ):
        self.host = host or os.getenv("FREESWITCH_ESL_HOST", "127.0.0.1")
        self.port = port or int(os.getenv("FREESWITCH_ESL_PORT", "8021"))
        self.password = password or os.getenv("FREESWITCH_ESL_PASSWORD", "")
        self._on_event = on_event
        self._running = False

    async def run_forever(self) -> None:
        self._running = True
        while self._running:
            try:
                reader, writer = await asyncio.open_connection(self.host, self.port)
                await reader.readuntil(b"\n\n")
                writer.write(f"auth {self.password}\n\n".encode("utf-8"))
                await writer.drain()
                await reader.readuntil(b"\n\n")
                writer.write(
                    b"event plain CHANNEL_ANSWER CHANNEL_HANGUP_COMPLETE DTMF CUSTOM callcenter::info\n\n"
                )
                await writer.drain()
                logger.info("Connected to FreeSWITCH ESL event stream at {}:{}", self.host, self.port)

                while self._running:
                    block = await reader.readuntil(b"\n\n")
                    evt = parse_esl_event_block(block.decode("utf-8", errors="replace"))
                    if evt is not None:
                        await self._on_event(evt)
            except asyncio.CancelledError:
                self._running = False
                raise
            except Exception as exc:
                logger.warning("FreeSWITCH ESL listener reconnecting after error: {}", exc)
                await asyncio.sleep(3.0)

    def stop(self) -> None:
        self._running = False
