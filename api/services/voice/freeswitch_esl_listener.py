"""Async FreeSWITCH Inbound ESL Event Listener bridging live telephony events to DB, MinIO & SSE."""

import asyncio
from dataclasses import dataclass
import math
import os
from typing import Awaitable, Callable
from urllib.parse import unquote

from loguru import logger

from api.db import db_client
from api.services.contact_center.call_ownership import (
    assign_call_agent,
    clear_call_ownership,
    register_call_ownership,
)
from api.services.contact_center.event_hub import cc_event_hub
from api.services.storage import storage_fs
from api.utils.phone import normalize_phone_e164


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
        headers[k.strip()] = unquote(v.strip())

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


async def read_esl_frame(reader: asyncio.StreamReader) -> tuple[dict[str, str], str]:
    """Read a Content-Length-framed FreeSWITCH ESL message cleanly."""
    header_bytes = await reader.readuntil(b"\n\n")
    outer_headers: dict[str, str] = {}
    for line in header_bytes.decode("utf-8", errors="replace").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            outer_headers[k.strip()] = v.strip()

    content_length_raw = outer_headers.get("Content-Length", "0")
    content_length = int(content_length_raw) if content_length_raw.isdigit() else 0
    body = ""
    if content_length > 0:
        body_bytes = await reader.readexactly(content_length)
        body = body_bytes.decode("utf-8", errors="replace")
    return outer_headers, body


async def _upload_and_cleanup_recording(organization_id: int, call_uuid: str) -> str:
    s3_key = f"{organization_id}/recordings/{call_uuid}.wav"
    spool_root = os.getenv("CALLPILOT_RECORDINGS_DIR", "/var/spool/callpilot/recordings")
    local_path = os.path.join(spool_root, str(organization_id), f"{call_uuid}.wav")
    if os.path.exists(local_path):
        try:
            await storage_fs.aupload_file(local_path, s3_key)
            os.unlink(local_path)
            logger.info("Uploaded recording {} to {} and cleaned spool", local_path, s3_key)
        except Exception as exc:
            logger.error("Failed uploading recording {}: {}", local_path, exc)
    return s3_key


def _coerce_e164(raw: str | None, fallback: str) -> str:
    """Normalize FreeSWITCH caller/callee numbers to E.164, falling back for internal legs."""
    candidate = (raw or "").strip()
    if candidate:
        try:
            return normalize_phone_e164(candidate)
        except ValueError:
            logger.debug("Non-E.164 FreeSWITCH party {!r}; using fallback {}", candidate, fallback)
    return fallback


async def handle_esl_event(evt: ESLEvent) -> None:
    """Dispatch parsed FreeSWITCH ESL events to Contact Center SSE, MinIO & BTRC CDR persistence."""
    if evt.organization_id <= 0:
        return

    if evt.event_name == "CHANNEL_ANSWER":
        caller_e164 = evt.headers.get("Caller-Caller-ID-Number", "")
        await register_call_ownership(
            evt.call_uuid,
            organization_id=evt.organization_id,
            caller_e164=caller_e164,
            state="active",
        )
        cc_event_hub.publish(
            evt.organization_id,
            "call.answered",
            {
                "call_uuid": evt.call_uuid,
                "caller": caller_e164,
                "callee": evt.headers.get("Caller-Destination-Number", ""),
            },
        )
    elif evt.event_name == "DTMF":
        cc_event_hub.publish(
            evt.organization_id,
            "call.dtmf",
            {
                "call_uuid": evt.call_uuid,
                "digit": evt.headers.get("DTMF-Digit", ""),
                "duration": evt.headers.get("DTMF-Duration", ""),
            },
        )
    elif evt.event_name == "CUSTOM":
        agent_raw = evt.headers.get("variable_callpilot_agent_user_id") or evt.headers.get("CC-Agent", "")
        if agent_raw.isdigit():
            await assign_call_agent(evt.call_uuid, evt.organization_id, int(agent_raw))
        cc_event_hub.publish(
            evt.organization_id,
            "callcenter.info",
            {
                "call_uuid": evt.call_uuid,
                "subclass": evt.headers.get("Event-Subclass", ""),
                "action": evt.headers.get("CC-Action", ""),
                "queue": evt.headers.get("CC-Queue", ""),
                "agent": evt.headers.get("CC-Agent", ""),
            },
        )
    elif evt.event_name == "CHANNEL_HANGUP_COMPLETE":
        duration_raw = evt.headers.get("variable_billsec") or evt.headers.get("variable_duration") or "0"
        duration = int(duration_raw) if duration_raw.isdigit() else 0
        caller = _coerce_e164(
            evt.headers.get("variable_callpilot_caller_phone") or evt.headers.get("Caller-Caller-ID-Number"),
            "+8801700000000",
        )
        callee = _coerce_e164(
            evt.headers.get("variable_callpilot_callee_phone") or evt.headers.get("Caller-Destination-Number"),
            "+8809612000111",
        )
        direction = "OUTBOUND" if evt.headers.get("Call-Direction") == "outbound" else "INBOUND"
        disclosure = evt.headers.get("variable_callpilot_disclosure_played", "true").lower() == "true"

        await clear_call_ownership(evt.call_uuid)

        s3_key = await _upload_and_cleanup_recording(evt.organization_id, evt.call_uuid)
        await db_client.upsert_cdr(
            evt.organization_id,
            call_uuid=evt.call_uuid,
            direction=direction,
            caller_phone=caller,
            callee_phone=callee,
            duration_seconds=duration,
            recording_s3_key=s3_key,
            disclosure_played=disclosure,
            outcome=evt.headers.get("Hangup-Cause", "NORMAL_CLEARING").lower(),
        )
        if duration > 0 and hasattr(db_client, "increment_org_minutes_used"):
            await db_client.increment_org_minutes_used(
                evt.organization_id, max(1, math.ceil(duration / 60))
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
                await read_esl_frame(reader)
                writer.write(f"auth {self.password}\n\n".encode("utf-8"))
                await writer.drain()
                await read_esl_frame(reader)
                writer.write(
                    b"event plain CHANNEL_ANSWER CHANNEL_HANGUP_COMPLETE DTMF CUSTOM callcenter::info\n\n"
                )
                await writer.drain()
                await read_esl_frame(reader)
                logger.info(
                    "Connected to FreeSWITCH ESL event stream at {}:{}", self.host, self.port
                )

                while self._running:
                    outer_headers, body = await read_esl_frame(reader)
                    raw_event = body if body else "\n".join(
                        f"{k}: {v}" for k, v in outer_headers.items()
                    )
                    evt = parse_esl_event_block(raw_event)
                    if evt is not None:
                        try:
                            await self._on_event(evt)
                        except Exception as exc:
                            logger.warning(
                                "Error handling ESL event {} ({}): {}",
                                evt.event_name,
                                evt.call_uuid,
                                exc,
                            )
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning("FreeSWITCH ESL disconnected ({}); retrying in 5s", exc)
                await asyncio.sleep(5)

    def stop(self) -> None:
        self._running = False


if __name__ == "__main__":
    asyncio.run(FreeSWITCHESLEventListener().run_forever())
