"""H6 Hardening Tests: FreeSWITCH Assets, ESL Recording Spool -> MinIO -> BTRC 180d CDR, TURN HMAC & PG17 IPTSP Trunks."""

import base64
import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch
import uuid

import pytest
from sqlalchemy import text

from api.db.db_client import DBClient
from api.db.models import OrganizationModel
from api.routes import turn_credentials as turn_mod
from api.services.voice.freeswitch_esl_listener import (
    handle_esl_event,
    parse_esl_event_block,
)
from api.utils.crypto import decrypt_secret


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_1_freeswitch_assets_and_disclosure_lua_contract():
    """Verify FreeSWITCH disclosure Lua script, Bangla/English WAVs, and assert-audio-stream.sh exist and match spool path."""
    lua_path = REPO_ROOT / "telephony" / "freeswitch" / "scripts" / "callpilot_disclosure.lua"
    assert_sh = REPO_ROOT / "telephony" / "freeswitch" / "assert-audio-stream.sh"
    bn_wav = REPO_ROOT / "telephony" / "freeswitch" / "sounds" / "callpilot" / "disclosure_bn.wav"
    en_wav = REPO_ROOT / "telephony" / "freeswitch" / "sounds" / "callpilot" / "disclosure_en.wav"

    assert lua_path.is_file()
    assert assert_sh.is_file()
    assert bn_wav.is_file() and bn_wav.stat().st_size > 1000
    assert en_wav.is_file() and en_wav.stat().st_size > 1000

    lua_src = lua_path.read_text(encoding="utf-8")
    assert "callpilot_disclosure_played" in lua_src
    assert "/var/spool/callpilot/recordings/%s" in lua_src
    assert "disclosure_bn.wav" in lua_src
    assert "disclosure_en.wav" in lua_src


def test_2_turn_credentials_hmac_generation(monkeypatch):
    """Verify TURN REST API ephemeral HMAC-SHA1 credential format matches Coturn use-auth-secret."""
    monkeypatch.setattr(turn_mod, "TURN_SECRET", "h6-coturn-secret-key")
    monkeypatch.setattr(turn_mod, "TURN_HOST", "turn.callpilot.local")
    monkeypatch.setattr(turn_mod, "TURN_PORT", "3478")

    creds = turn_mod.generate_turn_credentials(user_id="agent-42", ttl=3600)
    assert creds["ttl"] == 3600
    assert creds["username"].endswith(":agent-42")
    expected_pw = base64.b64encode(
        hmac.new(
            b"h6-coturn-secret-key",
            creds["username"].encode("utf-8"),
            hashlib.sha1,
        ).digest()
    ).decode("utf-8")
    assert creds["password"] == expected_pw
    assert any("turn:turn.callpilot.local:3478" in uri for uri in creds["uris"])


@pytest.mark.asyncio
async def test_3_real_pg17_iptsp_trunk_did_and_esl_recording_cdr_retention(tmp_path, monkeypatch):
    """Verify PG17 non-superuser IPTSP encrypted trunks, E.164 DIDs, WAV spool upload & 180d CDR retention."""
    pg_url = os.getenv("CALLPILOT_PG_APP_TEST_URL")
    if not pg_url:
        pytest.skip("CALLPILOT_PG_APP_TEST_URL not set")

    client = DBClient(pg_url)
    suffix = uuid.uuid4().hex[:8]
    org_a_id = None
    org_b_id = None
    try:
        async with client.superadmin_session() as s:
            org_a = OrganizationModel(
                provider_id=f"h6-a-{suffix}",
                name=f"H6 Org A {suffix}",
                public_uuid=str(uuid.uuid4()),
            )
            org_b = OrganizationModel(
                provider_id=f"h6-b-{suffix}",
                name=f"H6 Org B {suffix}",
                public_uuid=str(uuid.uuid4()),
            )
            s.add_all([org_a, org_b])
            await s.flush()
            org_a_id = org_a.id
            org_b_id = org_b.id

        # 1. Provision BD IPTSP trunk with encrypted SIP password + E.164 DID under Org A
        trunk = await client.create_iptsp_trunk(
            org_a_id,
            name="Brilliant Primary SIP",
            provider_name="Brilliant Connect",
            sip_host="sip.brilliant.com.bd",
            sip_port=5060,
            transport="udp",
            auth_username="cp_user_1",
            password="iptsp-sip-password-bd",
            outbound_clid="09612000111",
            max_channels=30,
        )
        assert trunk.encrypted_password and trunk.encrypted_password != "iptsp-sip-password-bd"
        assert decrypt_secret(trunk.encrypted_password) == "iptsp-sip-password-bd"
        assert trunk.outbound_clid_e164 == "+8809612000111"

        did = await client.create_tenant_did(
            org_a_id,
            raw_phone="09612000111",
            trunk_id=trunk.id,
            default_language="bn-BD",
            recording_enabled=True,
        )
        assert did.phone_e164 == "+8809612000111"

        # Tenant isolation: Org B sees 0 trunks & 0 DIDs
        assert await client.list_iptsp_trunks(org_b_id) == []
        assert await client.list_tenant_dids(org_b_id) == []

        # 2. Seed subscription + spool WAV file -> handle_esl_event(CHANNEL_HANGUP_COMPLETE)
        await client.upsert_org_subscription(org_a_id, plan_code="starter", status="active")
        call_uuid = str(uuid.uuid4())
        org_dir = tmp_path / str(org_a_id)
        org_dir.mkdir(parents=True)
        wav_file = org_dir / f"{call_uuid}.wav"
        wav_file.write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00")
        monkeypatch.setenv("CALLPILOT_RECORDINGS_DIR", str(tmp_path))

        uploaded: list[tuple[str, str]] = []

        async def fake_upload(local_path: str, s3_key: str) -> None:
            uploaded.append((local_path, s3_key))

        raw_hangup = (
            "Event-Name: CHANNEL_HANGUP_COMPLETE\n"
            f"Unique-ID: {call_uuid}\n"
            f"variable_callpilot_org_id: {org_a_id}\n"
            "variable_billsec: 75\n"
            "variable_callpilot_disclosure_played: true\n"
            "Caller-Caller-ID-Number: 01712345678\n"
            "Caller-Destination-Number: 09612000111\n"
            "Call-Direction: inbound\n"
            "Hangup-Cause: NORMAL_CLEARING\n"
        )
        evt = parse_esl_event_block(raw_hangup)
        assert evt is not None

        with (
            patch("api.services.voice.freeswitch_esl_listener.db_client", client),
            patch("api.services.voice.freeswitch_esl_listener.storage_fs.aupload_file", side_effect=fake_upload),
        ):
            await handle_esl_event(evt)

        assert uploaded == [(str(wav_file), f"{org_a_id}/recordings/{call_uuid}.wav")]
        assert not wav_file.exists(), "Local recording spool file should be deleted after upload"

        cdr = await client.get_cdr_by_uuid(org_a_id, call_uuid)
        assert cdr is not None
        assert cdr.disclosure_played is True
        assert cdr.recording_s3_key == f"{org_a_id}/recordings/{call_uuid}.wav"
        assert cdr.duration_seconds == 75
        assert cdr.retention_until >= datetime.now(UTC) + timedelta(days=179)

        # Org B cannot read Org A's CDR
        assert await client.get_cdr_by_uuid(org_b_id, call_uuid) is None

        sub = await client.get_org_subscription(org_a_id)
        assert sub is not None and sub.minutes_used == 2  # ceil(75/60)

        # 3. Verify FreeSWITCH URL-encoded headers (%2B880...) & non-E.164 internal leg fallback (0000000000)
        internal_uuid = str(uuid.uuid4())
        raw_internal_hangup = (
            "Event-Name: CHANNEL_HANGUP_COMPLETE\n"
            f"Unique-ID: {internal_uuid}\n"
            f"variable_callpilot_org_id: {org_a_id}\n"
            "variable_billsec: 12\n"
            "variable_callpilot_caller_phone: %2B8801711223344\n"
            "Caller-Caller-ID-Number: 0000000000\n"
            "Caller-Destination-Number: 9197\n"
            "Call-Direction: outbound\n"
            "Hangup-Cause: NORMAL_CLEARING\n"
        )
        internal_evt = parse_esl_event_block(raw_internal_hangup)
        assert internal_evt is not None
        assert internal_evt.headers["variable_callpilot_caller_phone"] == "+8801711223344"

        with (
            patch("api.services.voice.freeswitch_esl_listener.db_client", client),
            patch("api.services.voice.freeswitch_esl_listener.storage_fs.aupload_file", side_effect=fake_upload),
        ):
            await handle_esl_event(internal_evt)

        internal_cdr = await client.get_cdr_by_uuid(org_a_id, internal_uuid)
        assert internal_cdr is not None
        assert internal_cdr.caller_e164 == "+8801711223344"
        assert internal_cdr.callee_e164 == "+8809612000111"
        assert internal_cdr.direction == "OUTBOUND"
    finally:
        for oid in (org_a_id, org_b_id):
            if oid is not None:
                async with client.superadmin_session() as s:
                    await s.execute(text("DELETE FROM call_detail_records WHERE organization_id = :o"), {"o": oid})
                    await s.execute(text("DELETE FROM tenant_dids WHERE organization_id = :o"), {"o": oid})
                    await s.execute(text("DELETE FROM iptsp_trunks WHERE organization_id = :o"), {"o": oid})
                    await s.execute(text("DELETE FROM org_subscriptions WHERE organization_id = :o"), {"o": oid})
                    await s.execute(text("DELETE FROM organizations WHERE id = :o"), {"o": oid})
        await client.engine.dispose()
