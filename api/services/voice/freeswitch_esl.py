"""Async FreeSWITCH Event Socket Library (ESL) adapter for multi-tenant call control."""

import asyncio
import os
from dataclasses import dataclass

from api.utils.phone import normalize_phone_e164


@dataclass(frozen=True)
class ESLCommand:
    command: str
    args: str

    def format_api(self) -> str:
        return f"api {self.command} {self.args}".strip()


class FreeSWITCHESLClient:
    """Lightweight async ESL client for FreeSWITCH telephony edge commands."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        password: str | None = None,
    ):
        self.host = host or os.getenv("FREESWITCH_ESL_HOST", "127.0.0.1")
        self.port = port or int(os.getenv("FREESWITCH_ESL_PORT", "8021"))
        self.password = password or os.getenv("FREESWITCH_ESL_PASSWORD", "")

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
        dest_e164 = normalize_phone_e164(destination_phone)
        clid_e164 = normalize_phone_e164(caller_id)
        vars_str = (
            f"origination_caller_id_number={clid_e164},"
            f"callpilot_org_id={organization_id},"
            f"callpilot_lang={language},"
            f"callpilot_record_enabled={'true' if record_enabled else 'false'}"
        )
        return ESLCommand(
            command="originate",
            args=f"{{{vars_str}}}sofia/gateway/org_{organization_id}_{trunk_gateway}/{dest_e164} {target_extension} XML org_{organization_id}",
        )

    def build_transfer_to_queue_command(
        self, *, call_uuid: str, organization_id: int, queue_name: str
    ) -> ESLCommand:
        return ESLCommand(
            command="uuid_transfer",
            args=f"{call_uuid} queue_{queue_name} XML org_{organization_id}",
        )

    def build_supervisor_monitor_command(
        self, *, supervisor_uuid: str, target_call_uuid: str, mode: str
    ) -> ESLCommand:
        if mode not in {"listen", "whisper", "barge"}:
            raise ValueError(f"Unsupported monitor mode: {mode}")
        flags = {"listen": "", "whisper": "w", "barge": "b"}[mode]
        return ESLCommand(
            command="uuid_eavesdrop",
            args=f"{supervisor_uuid} {target_call_uuid} {flags}".strip(),
        )

    def build_hold_command(self, *, call_uuid: str, hold: bool) -> ESLCommand:
        return ESLCommand(
            command="uuid_hold",
            args=f"{'' if hold else 'off '}{call_uuid}".strip(),
        )

    def build_mute_command(self, *, call_uuid: str, mute: bool) -> ESLCommand:
        return ESLCommand(
            command="uuid_audio",
            args=f"{call_uuid} start read mute {'1' if mute else '0'}",
        )

    def build_dtmf_command(self, *, call_uuid: str, digits: str) -> ESLCommand:
        return ESLCommand(command="uuid_send_dtmf", args=f"{call_uuid} {digits}")

    async def send_command(self, cmd: ESLCommand, timeout: float = 5.0) -> str:
        """Send an ESL API command over TCP when FreeSWITCH is reachable."""
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(self.host, self.port), timeout=timeout
        )
        try:
            await reader.readuntil(b"\n\n")
            writer.write(f"auth {self.password}\n\n".encode("utf-8"))
            await writer.drain()
            await reader.readuntil(b"\n\n")
            writer.write(f"{cmd.format_api()}\n\n".encode("utf-8"))
            await writer.drain()
            response = await asyncio.wait_for(reader.read(4096), timeout=timeout)
            return response.decode("utf-8", errors="replace")
        finally:
            writer.close()
            await writer.wait_closed()
