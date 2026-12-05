# Workstream H3 Plan — Compliance: DND, Consent, Calling Hours & Quota (C3)

**Status:** Awaiting User Approval  
**Target Finding:** `C3` (Critical — DND, Consent, Calling-Hours & Quota Guard Bypass / Out-of-Hours Deferral / Fail-Closed Subscription)

---

## 1. Root Cause & Gap Summary

1. **Direct Outbound Paths Bypass `dial_guard` & Local Quota:**
   - `api/routes/telephony.py` (`initiate_call`, line 275) and `api/routes/public_agent.py` (`_initiate_call`, line 362) call `provider.initiate_call(...)` without running CallPilot's DND check, PDPA 2026 consent check, calling-hours check, or `check_local_quota`. Only `api/services/campaign/campaign_call_dispatcher.py` currently invokes them.
2. **Fail-Open Missing Subscription Row:**
   - In `campaign_call_dispatcher.py:331` (`if sub is not None:`), an organization without an `org_subscriptions` row skips `check_local_quota(...)` completely (fail-open).
3. **Out-of-Hours Contacts Fail Permanently Instead of Deferring:**
   - When `check_outbound_dial_allowed` returns `outside_calling_hours`, `campaign_call_dispatcher.py:326` raises `ValueError`, which causes `_finish_interrupted_dispatch` to mark the `QueuedRun` / `WorkflowRun` failed instead of computing the next valid window (`next_calling_window_utc`) and re-queuing with `queued_runs.scheduled_for`.
4. **Hardcoded Calling Hours (09:00–20:00):**
   - `dial_guard.py` hardcodes `start_hour=9, end_hour=20, timezone_name="Asia/Dhaka"` instead of reading per-org (or global default) calling-hours settings stored in `organization_configurations` (or org settings) while keeping server-side `Asia/Dhaka` defaults and bounded safe bounds (`0 <= start < end <= 23` / `24`).
5. **Voice Opt-Out & Compliance Auditability:**
   - Ensure voice opt-out phrases / DTMF or `call_intelligence.py` post-call DND upsert works seamlessly alongside a shared compliance gate, and every blocked/deferred dial records a clear audit/metric reason without leaking PII.

---

## 2. Proposed Changes (Single Shared Compliance + Quota Gate)

1. **Centralize Compliance + Local Quota Enforcement (`api/services/compliance/dial_guard.py` & new helper `enforce_outbound_compliance`):**
   - Add `compute_next_calling_window_utc(now_utc, start_hour, end_hour, timezone_name)` to return the exact UTC `datetime` for the next valid `start_hour` in `Asia/Dhaka` (or configured org TZ).
   - Add `get_org_calling_window(organization_id)` reading `OrganizationConfigurationKey` `"calling_hours"` (JSON `{start_hour, end_hour, timezone}`, defaulting to `{9, 20, "Asia/Dhaka"}`). Expose `GET/PUT /api/v1/compliance/calling-hours` (`ORG_ADMIN` / `SUPER_ADMIN`, read allowed for `SUPERVISOR`/`ANALYST`/`AGENT`) in `api/routes/crm_kb_compliance.py` so tenants can configure compliant hours (optional, safe defaults).
   - Add async `enforce_outbound_compliance(organization_id, raw_phone, *, allow_defer=False)`:
     - Normalizes E.164 via `normalize_phone_e164`.
     - Loads `dnd_set`, `consented_set`, `calling_window`, and `sub = await db_client.get_org_subscription(organization_id)` inside tenant context.
     - **Fail-closed subscription/quota:** if `sub is None`, raise `OutboundComplianceError("missing_subscription", http_status=402, detail="Active subscription required for outbound calls")`. Otherwise check `check_local_quota(minutes_used=int(sub.minutes_used or 0), plan_code=sub.plan_code, status=sub.status)` and reject with HTTP `402` if suspended/canceled/over-quota.
     - **DND / Consent / Hours:** reject `invalid_phone` (`422`), `dnd_blocked` (`403`), `missing_consent` (`403`), and `outside_calling_hours` (`403` for synchronous API triggers, or typed `OutboundDeferredError(next_window_utc=...)` when `allow_defer=True`).
2. **Enforce on ALL Outbound Call Paths (No Bypass):**
   - `api/routes/telephony.py` (`initiate_call`): call `enforce_outbound_compliance(user.selected_organization_id, phone_number)` **before** allocating concurrency slot / creating `WorkflowRun` / calling `provider.initiate_call`. Map to HTTP `402`/`403`/`422`. Also add a guard helper test ensuring test/manual UI test calls cannot silently dial DND numbers.
   - `api/routes/public_agent.py` (`_initiate_call` covering all 4 public/embed routes): call `enforce_outbound_compliance(target.organization_id, request.phone_number)` before acquiring concurrency slot / calling `provider.initiate_call`.
   - `api/services/campaign/campaign_call_dispatcher.py` (`dispatch_call`): call `enforce_outbound_compliance(campaign.organization_id, phone_number, allow_defer=True)`. Catch `OutboundDeferredError` cleanly: return `queued_run` back to `state="queued"` with `scheduled_for=err.next_window_utc` (no `failed` state, no `circuit_breaker` trip, release concurrency slot cleanly).
3. **Ensure Batch Campaign Retry / Orchestrator Respects `scheduled_for`:**
   - Verify `db_client` queued-run claim queries skip rows where `scheduled_for > NOW()` (already indexed in `api/db/models.py:1118` — verify exact query in `campaign_client.py` and keep SQLite/PG compatible).
4. **Tests (`api/tests/test_h3_compliance_dial_guard.py` + `test_hardening_integration.py`):**
   - Test DND blocked (`403`), missing consent (`403`), outside calling hours (`403` sync), and missing subscription (`402` fail-closed) on:
     - `POST /api/v1/telephony/initiate-call` (`routes/telephony.py`)
     - `POST /api/v1/public/agent/{id}/call` (`routes/public_agent.py`)
     - `CampaignCallDispatcher.dispatch_call`
   - Test out-of-hours campaign dispatch defers (`state="queued"`, `scheduled_for` equals next 09:00 `Asia/Dhaka` in UTC, concurrency slot released) instead of failing.
   - Test configurable calling-hours endpoint (`ORG_ADMIN` RBAC + validation + enforcement) and live PG17 non-superuser RLS compatibility for compliance tables (`dnd_registry`, `customer_consents`, `org_subscriptions`, `queued_runs`).

---

## 3. Gate Verification Command (Post-Implementation)

```bash
PG_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' single-vm-postgres-1)
APP_PASS=$(grep "^POSTGRES_APP_PASSWORD=" api/.env | cut -d= -f2-)
PYTHONPATH=. ENVIRONMENT=test CALLPILOT_PG_APP_TEST_URL="postgresql+asyncpg://callpilot_app:${APP_PASS}@${PG_IP}:5432/callpilot" DATABASE_URL=sqlite+aiosqlite:///:memory: REDIS_URL=redis://localhost:6379/0 .venv/bin/pytest api/tests/test_h3_compliance_dial_guard.py api/tests/test_phase4_crm_kb_campaigns.py api/tests/test_phase1_foundation.py api/tests/test_h1_tenant_isolation_pg.py api/tests/test_h2_call_control_esl.py api/tests/test_hardening_integration.py -v --tb=short
```

Waiting for your `approve` to begin H3 implementation.
