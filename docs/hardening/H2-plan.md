# Workstream H2 Plan — Call Control Ownership, Input Validation & Hardened ESL Client (C2 + H1-ESL)

**Status:** Awaiting approval before implementation  
**Addresses:** Critical Finding **C2** (cross-tenant IDOR on `/api/v1/cc/*`, unvalidated ESL arguments) and High Finding **H1-ESL** (one-shot TCP ESL client ignoring `-ERR`, 4KB truncation, empty default password, listener resilience)

---

## 1. Scope & Concrete Changes

### 1.1 Call Ownership Resolution & Agent/Supervisor Authorization (C2)
1. **Active Call Ownership Registry (`api/services/contact_center/call_ownership.py`):**
   - Persist and resolve `{call_uuid -> {organization_id, assigned_agent_user_id, caller_e164, queue_name, state}}` in Redis (`callpilot:cc:call:{call_uuid}` with TTL + in-memory fallback for single-process unit tests), plus fallback lookup in `call_detail_records` (`db_client.get_cdr_by_uuid(org_id, call_uuid)`).
   - Register call ownership automatically when:
     - `FreeSWITCHESLEventListener` receives `CHANNEL_ANSWER` / `CUSTOM callcenter::info` (`agent_bridged` sets `assigned_agent_user_id` if present),
     - `POST /api/v1/cc/handoff` initiates a queue transfer.
   - Add `assert_call_control_authorized(call_uuid, ctx, require_assigned_agent=False)`:
     - Checks active call registry & CDRs. If `call_uuid` is unknown OR belongs to a different `organization_id`, return **HTTP `404`** (prevents cross-tenant enumeration & IDOR).
     - For `AGENT` role on active-call actions (`hold`, `mute`, `wrap-up`, `dtmf`, `transfer`), verify the call is assigned to `ctx.user.id` (when an assignee is recorded); `SUPERVISOR`, `ORG_ADMIN`, `SUPER_ADMIN` may act on any call belonging to their organization (`ctx.organization_id`).

### 1.2 Strict Allowlist Validation / Injection Prevention (C2)
- In `api/services/voice/freeswitch_esl.py` & `api/routes/contact_center.py`:
  - `validate_call_uuid(value)`: enforce RFC-4122 UUID (or strict `[a-zA-Z0-9-]{8,64}` matching FreeSWITCH UUIDs) — **reject spaces, `\r`, `\n`, semicolons, quotes, shell metacharacters with HTTP `422`**.
  - `validate_queue_name(value)`: strict `^[a-zA-Z0-9_-]{2,64}$`.
  - `validate_dtmf_digits(digits)`: strict `^[0-9*#A-Da-d]{1,32}$`.
  - `validate_monitor_mode(mode)`: strict `{"listen", "whisper", "barge"}` (`supervisor_uuid` validated via `validate_call_uuid`).
  - Add DTMF endpoint `POST /api/v1/cc/calls/{call_uuid}/dtmf` and transfer endpoint `POST /api/v1/cc/calls/{call_uuid}/transfer` if needed by softphone, both strictly using `validate_*` + `assert_call_control_authorized`.

### 1.3 Production-Grade `FreeSWITCHESLClient` (`api/services/voice/freeswitch_esl.py` & `freeswitch_esl_listener.py`)
- Rewrite `FreeSWITCHESLClient` to support:
  - **No empty password silent auth:** fail loudly if `FREESWITCH_ESL_EXECUTE=true` and `FREESWITCH_ESL_PASSWORD` is empty.
  - **Persistent / pooled TCP connection** protected by `asyncio.Lock`, with configurable `connect_timeout` / `command_timeout`.
  - **Full ESL `Content-Length` frame reading (`read_esl_frame`)** instead of 4096-byte truncated `recv(4096)`!
  - **Strict reply parsing:** parse `-ERR ...` vs `+OK ...`; raise `ESLCommandError` on `-ERR` (surfaced cleanly as HTTP `502` on call-control routes).
  - **Automatic reconnect with exponential backoff** on broken pipe / timeout (`max_retries=2`), plus `health_check()` executing `api status`.

---

## 2. Files to Create / Modify
- `api/services/contact_center/call_ownership.py` (new)
- `api/services/voice/freeswitch_esl.py` (strict validators, persistent ESL connection pool, `Content-Length` framing, `+OK`/`-ERR` parser, timeouts/retries, `health_check`)
- `api/services/voice/freeswitch_esl_listener.py` (update call ownership registry on `CHANNEL_ANSWER`, `CUSTOM callcenter::info`, `CHANNEL_HANGUP_COMPLETE`)
- `api/routes/contact_center.py` (enforce `validate_*` + `assert_call_control_authorized` on `handoff`, `hold`, `mute`, `dtmf`, `transfer`, `wrap-up`, `monitor`)
- `api/tests/test_h2_call_control_esl.py` (new integration & fuzz tests)

---

## 3. Planned Tests & Exact Gate Commands

### 3.1 Regression & Security Tests (`api/tests/test_h2_call_control_esl.py`)
1. Cross-tenant IDOR matrix across ALL call endpoints (`hold`, `mute`, `wrap-up`, `monitor`, `handoff`) — Tenant B targeting Tenant A's `call_uuid` receives `404`; unassigned Agent A acting on Agent B's assigned call receives `403`.
2. Fuzz/injection test suite passing `"abc\nuuid_kill all"`, `"uuid; bgapi ..."`, `"queue with spaces"`, `"12#;system"`, oversized strings to every endpoint -> rejected with HTTP `422` (`ValueError`), zero commands sent to ESL.
3. Mock TCP ESL server protocol tests verifying: `Content-Length` multi-chunk replies (`>4096` bytes), `-ERR` raising `ESLCommandError` -> HTTP `502`, connection drop auto-reconnect, empty password fail-fast, and `timeout` handling.

### 3.2 Exact Gate Commands
```bash
PYTHONPATH=. ENVIRONMENT=test DATABASE_URL=sqlite+aiosqlite:///:memory: REDIS_URL=redis://localhost:6379/0 .venv/bin/pytest api/tests/test_h2_call_control_esl.py api/tests/test_phase3_contact_center.py api/tests/test_h1_tenant_isolation_pg.py api/tests/test_hardening_integration.py -v
```

**Waiting for your approval on `H2-plan.md` before implementing Workstream H2.**
