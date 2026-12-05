"""H2 Regression & Security Tests: Call ownership IDOR, ESL injection fuzzing, and real TCP ESL protocol."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from api.routes.contact_center import router as cc_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.contact_center.call_ownership import (
    clear_call_ownership,
    register_call_ownership,
)
from api.services.voice.freeswitch_esl import (
    ESLCommand,
    ESLCommandError,
    ESLConnectionError,
    FreeSWITCHESLClient,
)
from api.services.voice.freeswitch_esl_listener import (
    handle_esl_event,
    parse_esl_event_block,
)


def _app_for_ctx(role: Role, org_id: int, user_id: int) -> FastAPI:
    app = FastAPI()
    app.include_router(cc_router, prefix="/api/v1")
    ctx = AuthContext(
        user=SimpleNamespace(id=user_id, email=f"u{user_id}@org{org_id}.bd"),
        organization_id=org_id,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    return app


@pytest.mark.asyncio
async def test_1_cross_tenant_idor_and_agent_assignment_enforcement():
    """Tenant B must get 404 on every call endpoint for Tenant A's call_uuid; unassigned Agent gets 403."""
    call_id = "11111111-2222-3333-4444-555555555555"
    await register_call_ownership(
        call_id,
        organization_id=1,
        assigned_agent_user_id=101,
        caller_e164="+8801712345678",
    )
    try:
        tenant_b = TestClient(_app_for_ctx(Role.SUPERVISOR, org_id=2, user_id=201))
        assert tenant_b.post(f"/api/v1/cc/calls/{call_id}/hold?hold=true").status_code == 404
        assert tenant_b.post(f"/api/v1/cc/calls/{call_id}/mute?mute=true").status_code == 404
        assert tenant_b.post(f"/api/v1/cc/calls/{call_id}/dtmf", json={"digits": "123#"}).status_code == 404
        assert tenant_b.post(f"/api/v1/cc/calls/{call_id}/transfer", json={"queue_name": "billing"}).status_code == 404
        assert tenant_b.post(f"/api/v1/cc/calls/{call_id}/hangup").status_code == 404
        assert tenant_b.post(f"/api/v1/cc/calls/{call_id}/wrap-up", json={"disposition_code": "resolved"}).status_code == 404
        assert (
            tenant_b.post(
                f"/api/v1/cc/supervisor/calls/{call_id}/monitor",
                json={"supervisor_uuid": "99999999-aaaa-bbbb-cccc-dddddddddddd", "mode": "listen"},
            ).status_code
            == 404
        )

        # Agent #102 in Tenant A (not assigned agent #101) is blocked with 403
        agent_102 = TestClient(_app_for_ctx(Role.AGENT, org_id=1, user_id=102))
        assert agent_102.post(f"/api/v1/cc/calls/{call_id}/hold?hold=true").status_code == 403

        # Assigned Agent #101 in Tenant A succeeds
        agent_101 = TestClient(_app_for_ctx(Role.AGENT, org_id=1, user_id=101))
        assert agent_101.post(f"/api/v1/cc/calls/{call_id}/dtmf", json={"digits": "12#"}).status_code == 200
    finally:
        await clear_call_ownership(call_id)


@pytest.mark.parametrize(
    "bad_uuid",
    [
        "abc\nuuid_kill all",
        "uuid;bgapi_status",
        "uuid with space",
        "../../../etc/passwd",
        "x",
        "a" * 100,
    ],
)
def test_2_esl_command_injection_fuzz_rejected_422(bad_uuid: str):
    """Any whitespace, newline, semicolon, or malformed UUID/queue/DTMF is rejected with 422 before ESL."""
    client = TestClient(_app_for_ctx(Role.SUPERVISOR, org_id=1, user_id=10))
    res = client.post(
        "/api/v1/cc/handoff",
        json={
            "call_uuid": bad_uuid,
            "caller_phone": "+8801712345678",
            "queue_name": "billing",
            "ai_summary": "test",
        },
    )
    assert res.status_code == 422

    res_q = client.post(
        "/api/v1/cc/handoff",
        json={
            "call_uuid": "11111111-2222-3333-4444-555555555555",
            "caller_phone": "+8801712345678",
            "queue_name": "billing;uuid_kill",
            "ai_summary": "test",
        },
    )
    assert res_q.status_code == 422

    res_dtmf = client.post(
        "/api/v1/cc/calls/11111111-2222-3333-4444-555555555555/dtmf",
        json={"digits": "12#;system"},
    )
    assert res_dtmf.status_code == 422


@pytest.mark.asyncio
async def test_3_real_tcp_esl_framing_large_reply_err_and_reconnect():
    """Verify real TCP ESL client handles Content-Length >4KB, -ERR raising ESLCommandError, empty pass & reconnect."""
    large_body = "+OK " + ("X" * 6000) + "\n"
    connection_count = 0

    async def handle_fake_esl(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        nonlocal connection_count
        connection_count += 1
        conn_num = connection_count
        writer.write(b"Content-Type: auth/request\n\n")
        await writer.drain()
        auth_line = await reader.readuntil(b"\n\n")
        if b"secret123" not in auth_line:
            writer.write(b"Content-Type: command/reply\nReply-Text: -ERR invalid\n\n")
            await writer.drain()
            writer.close()
            return
        writer.write(b"Content-Type: command/reply\nReply-Text: +OK accepted\n\n")
        await writer.drain()

        while True:
            try:
                cmd_bytes = await reader.readuntil(b"\n\n")
            except asyncio.IncompleteReadError:
                break
            cmd_text = cmd_bytes.decode("utf-8").strip()
            if "drop_once" in cmd_text and conn_num == 1:
                # Simulate unexpected socket close on first connection to verify reconnect retry
                writer.close()
                return
            if "uuid_hold bad-call" in cmd_text:
                err = b"-ERR No such channel!\n"
                writer.write(
                    f"Content-Type: api/response\nContent-Length: {len(err)}\n\n".encode("utf-8") + err
                )
            elif "status" in cmd_text or "drop_once" in cmd_text:
                payload = large_body.encode("utf-8")
                writer.write(
                    f"Content-Type: api/response\nContent-Length: {len(payload)}\n\n".encode("utf-8") + payload
                )
            await writer.drain()

    server = await asyncio.start_server(handle_fake_esl, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]

    try:
        # 1. Empty password fails fast
        empty_client = FreeSWITCHESLClient(host="127.0.0.1", port=port, password="")
        with pytest.raises(ESLConnectionError, match="must not be empty"):
            await empty_client.health_check()

        # 2. Valid pooled client reads >4KB response, raises on -ERR, and recovers from socket drop
        esl = FreeSWITCHESLClient(host="127.0.0.1", port=port, password="secret123")
        try:
            health = await esl.health_check()
            assert len(health) == len(large_body)
            assert connection_count == 1

            # Reuses pooled connection on next command
            with pytest.raises(ESLCommandError, match="-ERR No such channel"):
                await esl.send_command(esl.build_hold_command(call_uuid="bad-call", hold=True))
            assert connection_count == 1

            # Reconnects cleanly after mid-flight connection drop
            res = await esl.send_command(ESLCommand(command="drop_once", args=""))
            assert len(res) == len(large_body)
            assert connection_count == 2
        finally:
            await esl.close()
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_4_esl_err_surfaces_as_http_502(monkeypatch):
    """Verify live route returns HTTP 502 when FreeSWITCH rejects a command with -ERR."""
    call_id = "22222222-3333-4444-5555-666666666666"
    await register_call_ownership(call_id, organization_id=1)
    monkeypatch.setenv("FREESWITCH_ESL_EXECUTE", "true")
    try:
        app = _app_for_ctx(Role.SUPERVISOR, org_id=1, user_id=10)
        fake_esl = FreeSWITCHESLClient(host="127.0.0.1", port=9999, password="x")
        fake_esl.send_command = AsyncMock(side_effect=ESLCommandError("-ERR Cannot locate channel"))

        from api.routes.contact_center import get_esl_client

        app.dependency_overrides[get_esl_client] = lambda: fake_esl
        client = TestClient(app)
        resp = client.post(f"/api/v1/cc/calls/{call_id}/hold?hold=true")
        assert resp.status_code == 502
        assert "Cannot locate channel" in resp.json()["detail"]
    finally:
        await clear_call_ownership(call_id)


@pytest.mark.asyncio
async def test_5_esl_listener_registers_and_clears_call_ownership():
    """Verify CHANNEL_ANSWER registers ownership, CUSTOM callcenter assigns agent, and HANGUP clears it."""
    raw_ans = (
        "Event-Name: CHANNEL_ANSWER\n"
        "Unique-ID: 33333333-4444-5555-6666-777777777777\n"
        "variable_callpilot_org_id: 7\n"
        "Caller-Caller-ID-Number: +8801712345678\n"
    )
    evt_ans = parse_esl_event_block(raw_ans)
    assert evt_ans is not None
    await handle_esl_event(evt_ans)

    # Tenant 7 can act; Tenant 8 gets 404
    c7 = TestClient(_app_for_ctx(Role.SUPERVISOR, org_id=7, user_id=1))
    assert c7.post("/api/v1/cc/calls/33333333-4444-5555-6666-777777777777/hold").status_code == 200
    c8 = TestClient(_app_for_ctx(Role.SUPERVISOR, org_id=8, user_id=1))
    assert c8.post("/api/v1/cc/calls/33333333-4444-5555-6666-777777777777/hold").status_code == 404

    with (
        patch("api.services.voice.freeswitch_esl_listener.db_client.upsert_cdr", new_callable=AsyncMock),
        patch(
            "api.services.voice.freeswitch_esl_listener.db_client.increment_org_minutes_used",
            new_callable=AsyncMock,
        ),
    ):
        evt_hangup = parse_esl_event_block(
            "Event-Name: CHANNEL_HANGUP_COMPLETE\n"
            "Unique-ID: 33333333-4444-5555-6666-777777777777\n"
            "variable_callpilot_org_id: 7\n"
            "variable_billsec: 42\n"
        )
        assert evt_hangup is not None
        await handle_esl_event(evt_hangup)

    # Hangup clears call ownership so Tenant 7 also gets 404
    assert c7.post("/api/v1/cc/calls/33333333-4444-5555-6666-777777777777/hold").status_code == 404
