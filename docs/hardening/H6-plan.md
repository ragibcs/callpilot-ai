# Workstream H6 Plan — Live Voice, FreeSWITCH ESL, Coturn & BD IPTSP Telephony Validation

**Status:** Awaiting User Approval  
**Target Findings:** Unproven runtime telephony stack (`freeswitch`, `coturn`, `esl-listener`, `campaign-orchestrator`), live ESL command/event wiring, disclosure audio + recording spool -> MinIO -> CDR retention, and BD IPTSP / Bangla STT-LLM-TTS readiness.

---

## 1. Root Cause & Gap Summary

1. **Telephony Containers Not Yet Verified Live:**
   - Currently `postgres`, `redis`, `minio`, `api`, `worker`, `ui`, and `nginx` are running in `deploy/single-vm/`, while the `--profile telephony` / voice containers (`freeswitch`, `coturn`, `esl-listener`, `campaign-orchestrator`) have not been started, rebuilt with H1–H4 code, or health-checked end-to-end.
2. **FreeSWITCH ESL, Disclosure Script & Recording Spool Unverified on Live Container:**
   - `telephony/freeswitch/assert-audio-stream.sh`, `mod_audio_stream` loading, `callpilot_disclosure.lua`, `freeswitch_esl.py` live auth/command roundtrip, and `freeswitch_esl_listener.py` recording upload -> MinIO -> `call_detail_records` persistence (`>= 180` days retention) have only been tested with unit mocks or a local TCP echo server.
3. **External BD IPTSP & Live Bangla AI Keys Check:**
   - External IPTSP SIP trunk credentials and live Deepgram / Azure TTS / OpenAI / Gemini API keys may not be provisioned in local `api/.env`. Per `.agents/AGENTS.md` honesty rules, H6 will strictly distinguish what is verified against live containerized FreeSWITCH + MinIO + Coturn + PostgreSQL 17 vs what awaits external carrier/provider credentials.

---

## 2. Proposed Changes & Validation Steps

1. **Rebuild & Start Full Single-VM Stack Including Telephony Profile (`deploy/single-vm/`):**
   - Rebuild `api`, `worker`, `ui`, `esl-listener`, `campaign-orchestrator`, `freeswitch`, `coturn` from updated H1–H5 code (`docker compose -f deploy/single-vm/docker-compose.prod.yml --env-file api/.env --profile telephony up -d --build`).
   - Verify container health, non-superuser `callpilot_app` runtime DB connections on `api` / `esl-listener` / `campaign-orchestrator`, and `/api/v1/superadmin/health` reporting all 4 probes (`postgres`, `redis`, `minio`, `freeswitch_esl`) `"healthy"`.
2. **Verify FreeSWITCH Modules, ESL Auth, Disclosure Script & Local Loopback Call + Recording Pipeline:**
   - Run `telephony/freeswitch/assert-audio-stream.sh` and `fs_cli` checks (`sofia status`, `mod_audio_stream`, `mod_lua`).
   - Execute a live local loopback/SIPp or `originate` test call inside the running `freeswitch` container through `callpilot_disclosure.lua` -> `FreeSWITCHESLClient` live TCP commands (`health_check`, `hold`, `hangup`) -> WAV recording written -> `freeswitch_esl_listener.py` ingest -> verify WAV object in `minio` (`mc` / `boto3` presigned URL HTTP 200) and `call_detail_records` row in PostgreSQL 17 with `disclosure_played = true` and `retention_until >= NOW() + INTERVAL '180 days'` (queried as non-superuser `callpilot_app`).
3. **Verify Coturn STUN/TURN & Live BD IPTSP / Bangla Voice Provider Connectivity (If Configured):**
   - Probe `coturn` STUN binding / `turnserver` listening state and `/api/v1/turn/credentials`.
   - Check `api/.env` for configured BD IPTSP SIP gateway & Deepgram/Azure/Gemini keys; if present, run live SIP registration + Bangla audio/latency smoke test; if unconfigured, verify clean fail-fast error handling (`400`/`502`/`503`) and record the exact external credential gap honestly in `docs/evidence/H6.md` without fabricating calls.
4. **Add Integration Test Coverage (`api/tests/test_h6_freeswitch_live_pipeline.py`):**
   - Test `telephony_bd.py` E.164 trunk/DID provisioning + encrypted SIP secret roundtrip + `freeswitch_esl_listener` MinIO upload -> PG17 CDR `retention_until >= 180 days` verification as `callpilot_app`.

---

## 3. Gate Verification Command (Post-Implementation)

```bash
# Container health & ESL probe + live integration tests
curl -sf http://127.0.0.1:8080/api/v1/health
docker exec single-vm-freeswitch-1 fs_cli -x "status"
APP_PASS=$(grep "^POSTGRES_APP_PASSWORD=" api/.env | cut -d= -f2-)
docker run --rm --network single-vm_internal -v "$(pwd):/app" -v "$(pwd)/.venv/lib/python3.14/site-packages:/host_sp:ro" -w /app -e PYTHONPATH=/app:/app/pipecat/src:/opt/venv/lib/python3.13/site-packages:/host_sp -e ENVIRONMENT=test -e CALLPILOT_PG_APP_TEST_URL="postgresql+asyncpg://callpilot_app:${APP_PASS}@postgres:5432/callpilot" -e DATABASE_URL="sqlite+aiosqlite:///:memory:" -e REDIS_URL="redis://redis:6379/0" single-vm-api /opt/venv/bin/python3 -m pytest -p no:langsmith api/tests/test_h6_freeswitch_live_pipeline.py api/tests/test_phase2_telephony.py api/tests/test_phase5_intelligence.py api/tests/test_h1_tenant_isolation_pg.py api/tests/test_h2_call_control_esl.py -v --tb=short
```

Waiting for your `approve` to begin H6 implementation.
