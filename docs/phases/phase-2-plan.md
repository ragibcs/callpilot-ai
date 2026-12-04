# Phase 2 Plan — Voice Infrastructure & Bangladesh Telephony

**Phase:** 2 of 7  
**Branch:** `feat/phase-2-voice-telephony` (branched from `feat/phase-1-foundation`)  
**Status:** Implementing

## Scope
1. **FreeSWITCH Telephony Edge (`telephony/freeswitch/`):**
   - Adapt Apache-2.0 `ai-native-callcenter-main/freeswitch/` (`Dockerfile`, `conf/`, `scripts/`).
   - Add multi-tenant IPTSP SIP gateway template, WSS WebRTC SIP profile, recording-to-MinIO hook, and mandatory pre-call recording disclosure playback (`callpilot_disclosure.lua`).
   - Add `freeswitch` + `coturn` services under `--profile telephony` in `docker-compose-local.yaml`.
2. **Backend Telephony & Bangla Voice Presets:**
   - Alembic migration `c2b02f1e2a02`: `iptsp_trunks` (AES-256-GCM encrypted SIP credentials, `organization_id NOT NULL`, RLS) and `tenant_dids` (E.164 `+880`, route target AI agent or queue, `organization_id NOT NULL`, RLS).
   - `api/services/telephony/freeswitch_esl.py`: Async FreeSWITCH ESL adapter (originate, transfer, uuid_break, eavesdrop, gateway reload, registration status).
   - `api/services/telephony/freeswitch_pipecat_bridge.py`: FreeSWITCH ↔ Pipecat audio/SIP bridge with mandatory recording disclosure enforcement before call audio starts.
   - `api/services/voice/bangla_presets.py`: Production voice presets for `bn-BD` (Deepgram Nova-3 + Azure `bn-BD-NabanitaNeural`/`PradeepNeural`), `banglish` (Gemini Live native audio), and `en-US` (Deepgram + Azure/OpenAI), with E2E latency telemetry hooks.
   - `api/evals/bangla_voice_harness.py`: 30-call voice eval harness (10 Bangla, 10 Banglish, 10 English, 8kHz G.711 PCM/u-law) measuring WER, tool-call accuracy, barge-in latency, and E2E latency (<1.2s SLO).
   - `api/routes/telephony_bd.py`: Tenant-scoped CRUD for IPTSP SIP trunks, DIDs, registration status, and voice presets (enforcing 5-role RBAC + E.164 `+880` + AES-256-GCM encryption + audit logging).
3. **Frontend Settings → Telephony UI:**
   - `ui/src/app/(workspace)/settings/telephony/page.tsx`: IPTSP Trunks table (status dot + label, never color-only), Add Trunk modal (encrypted creds), Inbound DIDs routing table, and Bangla/English/Banglish voice preset preview.
4. **Verification & Gate:**
   - `alembic heads` -> single head `c2b02f1e2a02`.
   - `pytest api/tests/test_phase2_telephony.py` (trunk encryption at rest, E.164 `+880` validation, tenant isolation, RBAC, ESL command generation, mandatory disclosure check, 30-call Bangla/Banglish/English eval harness dry-run).
   - `vitest` UI test for Settings → Telephony rendering and states.
