"""Async FreeSWITCH Event Socket Library (ESL) client with strict allowlist validation,
Content-Length framing, reply parsing (+OK/-ERR), persistent pooled connection & backoff retries."""

import asyncio
from dataclasses import dataclass
import os
import re

from api.utils.phone import normalize_phone_e164

_CALL_UUID_RE = re.compile(r"^[a-zA-Z0-9-]{4,64}$")
_SAFE_IDENT_RE = re.compile(r"^[a-zA-Z0-9_-]{2,64}$")
_DTMF_RE = re.compile(r"^[0-9*#A-Da-d]{1,32}$")
_MONITOR_MODES = frozenset({"listen", "whisper", "barge"})


class ESLCommandError(RuntimeError):
    """Raised when FreeSWITCH replies with -ERR or an invalid ESL response."""


class ESLConnectionError(RuntimeError):
    """Raised when FreeSWITCH ESL cannot connect, authenticate, or times out."""


def validate_call_uuid(value: str) -> str:
    if not isinstance(value, str) or not _CALL_UUID_RE.match(value):
        raise ValueError(f"Invalid call_uuid format: {value!r}")
    return value


def validate_queue_name(value: str) -> str:
    if not isinstance(value, str) or not _SAFE_IDENT_RE.match(value):
        raise ValueError(f"Invalid queue_name format: {value!r}")
    return value


def validate_dtmf_digits(value: str) -> str:
    if not isinstance(value, str) or not _DTMF_RE.match(value):
        raise ValueError(f"Invalid DTMF digits: {value!r}")
    return value


def validate_trunk_gateway(value: str) -> str:
    if not isinstance(value, str) or not _SAFE_IDENT_RE.match(value):
        raise ValueError(f"Invalid trunk_gateway format: {value!r}")
    return value


def validate_monitor_mode(value: str) -> str:
    if not isinstance(value, str) or value not in _MONITOR_MODES:
        raise ValueError(f"Unsupported monitor mode: {value!r}")
    return value


async def read_esl_message(reader: asyncio.StreamReader, timeout: float = 5.0) -> tuple[dict[str, str], str]:
    """Read a complete FreeSWITCH ESL header block plus exact Content-Length payload."""
    header_bytes = await asyncio.wait_for(reader.readuntil(b"\n\n"), timeout=timeout)
    headers: dict[str, str] = {}
    for line in header_bytes.decode("utf-8", errors="replace").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip()] = v.strip()

    content_len_raw = headers.get("Content-Length", "0")
    content_len = int(content_len_raw) if content_len_raw.isdigit() else 0
    body = ""
    if content_len > 0:
        body_bytes = await asyncio.wait_for(reader.readexactly(content_len), timeout=timeout)
        body = body_bytes.decode("utf-8", errors="replace")
    return headers, body


@dataclass(frozen=True)
class ESLCommand:
    command: str
    args: str

    def format_api(self) -> str:
        cmd_line = f"api {self.command} {self.args}".strip()
        if "\n" in cmd_line or "\r" in cmd_line or "\x00" in cmd_line:
            raise ValueError("ESL command contains prohibited control characters")
        return cmd_line


class FreeSWITCHESLClient:
    """Pooled async ESL client with strict input validation and reply error checking."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        password: str | None = None,
    ):
        self.host = host or os.getenv("FREESWITCH_ESL_HOST", "127.0.0.1")
        self.port = port or int(os.getenv("FREESWITCH_ESL_PORT", "8021"))
        self.password = password if password is not None else os.getenv("FREESWITCH_ESL_PASSWORD", "")
        self._lock = asyncio.Lock()
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    def build_originate_command(
        self,
        *,
        organization_id: int,
        trunk_gateway: str,
        destination_phone: str,
        caller_id: str,
        language: str = "bn-BD",
        record_enabled: bool = True,
        target_extension: str = "callpilot_ai_bridge",
    ) -> ESLCommand:
        if organization_id <= 0:
            raise ValueError("organization_id must be positive")
        gw = validate_trunk_gateway(trunk_gateway)
        ext = validate_queue_name(target_extension)
        lang = validate_queue_name(language)
        dest_e164 = normalize_phone_e164(destination_phone)
        clid_e164 = normalize_phone_e164(caller_id)
        vars_str = (
            f"origination_caller_id_number={clid_e164},"
            f"callpilot_org_id={organization_id},"
            f"callpilot_lang={lang},"
            f"callpilot_record_enabled={'true' if record_enabled else 'false'}"
        )
        return ESLCommand(
            command="originate",
            args=f"{{{vars_str}}}sofia/gateway/org_{organization_id}_{gw}/{dest_e164} {ext} XML org_{organization_id}",
        )

    def build_transfer_to_queue_command(
        self, *, call_uuid: str, organization_id: int, queue_name: str
    ) -> ESLCommand:
        uid = validate_call_uuid(call_uuid)
        q = validate_queue_name(queue_name)
        return ESLCommand(
            command="uuid_transfer",
            args=f"{uid} queue_{q} XML org_{organization_id}",
        )

    def build_supervisor_monitor_command(
        self, *, supervisor_uuid: str, target_call_uuid: str, mode: str
    ) -> ESLCommand:
        sup_uid = validate_call_uuid(supervisor_uuid)
        tgt_uid = validate_call_uuid(target_call_uuid)
        m = validate_monitor_mode(mode)
        flags = {"listen": "", "whisper": "w", "barge": "b"}[m]
        return ESLCommand(
            command="uuid_eavesdrop",
            args=f"{sup_uid} {tgt_uid} {flags}".strip(),
        )

    def build_hold_command(self, *, call_uuid: str, hold: bool) -> ESLCommand:
        uid = validate_call_uuid(call_uuid)
        return ESLCommand(
            command="uuid_hold",
            args=f"{'' if hold else 'off '}{uid}".strip(),
        )

    def build_mute_command(self, *, call_uuid: str, mute: bool) -> ESLCommand:
        uid = validate_call_uuid(call_uuid)
        return ESLCommand(
            command="uuid_audio",
            args=f"{uid} start read mute {'1' if mute else '0'}",
        )

    def build_dtmf_command(self, *, call_uuid: str, digits: str) -> ESLCommand:
        uid = validate_call_uuid(call_uuid)
        d = validate_dtmf_digits(digits)
        return ESLCommand(command="uuid_send_dtmf", args=f"{uid} {d}")

    def build_hangup_command(self, *, call_uuid: str) -> ESLCommand:
        uid = validate_call_uuid(call_uuid)
        return ESLCommand(command="uuid_kill", args=uid)

    async def _close_locked(self) -> None:
        if self._writer is not None:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
        self._reader = None
        self._writer = None

    async def close(self) -> None:
        async with self._lock:
            await self._close_locked()

    async def _ensure_connected_locked(self, timeout: float = 5.0) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        if not self.password:
            raise ESLConnectionError("FREESWITCH_ESL_PASSWORD must not be empty")
        if self._reader is not None and self._writer is not None and not self._writer.is_closing():
            return self._reader, self._writer

        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), timeout=timeout
            )
            headers, _ = await read_esl_message(reader, timeout=timeout)
            if headers.get("Content-Type") != "auth/request":
                await self._close_writer(writer)
                raise ESLConnectionError(f"Unexpected ESL greeting: {headers}")
            writer.write(f"auth {self.password}\n\n".encode("utf-8"))
            await asyncio.wait_for(writer.drain(), timeout=timeout)
            auth_headers, _ = await read_esl_message(reader, timeout=timeout)
            reply = auth_headers.get("Reply-Text", "")
            if not reply.startswith("+OK"):
                await self._close_writer(writer)
                raise ESLConnectionError(f"ESL authentication failed: {reply!r}")
        except ESLConnectionError:
            raise
        except Exception as exc:
            raise ESLConnectionError(f"Failed connecting to ESL {self.host}:{self.port}: {exc}") from exc

        self._reader = reader
        self._writer = writer
        return reader, writer

    @staticmethod
    async def _close_writer(writer: asyncio.StreamWriter) -> None:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass

    async def send_command(
        self, cmd: ESLCommand, timeout: float = 5.0, max_retries: int = 2
    ) -> str:
        """Execute an ESL API command over the pooled connection, retrying transient drops."""
        api_line = cmd.format_api()
        async with self._lock:
            last_exc: Exception | None = None
            for attempt in range(max_retries + 1):
                try:
                    reader, writer = await self._ensure_connected_locked(timeout=timeout)
                    writer.write(f"{api_line}\n\n".encode("utf-8"))
                    await asyncio.wait_for(writer.drain(), timeout=timeout)
                    headers, body = await read_esl_message(reader, timeout=timeout)
                    payload = body if body else headers.get("Reply-Text", "")
                    stripped = payload.strip()
                    if stripped.startswith("-ERR"):
                        raise ESLCommandError(stripped)
                    return payload
                except ESLCommandError:
                    raise
                except ESLConnectionError as exc:
                    last_exc = exc
                    await self._close_locked()
                except Exception as exc:
                    last_exc = ESLConnectionError(f"ESL I/O error: {exc}")
                    await self._close_locked()

                if attempt < max_retries:
                    await asyncio.sleep(0.05 * (2**attempt))

            assert last_exc is not None
            raise last_exc

    async def health_check(self, timeout: float = 3.0) -> str:
        return await self.send_command(ESLCommand(command="status", args=""), timeout=timeout, max_retries=0)
