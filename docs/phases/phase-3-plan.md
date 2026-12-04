# Phase 3 Plan — Human Contact Center

**Phase:** 3 of 7  
**Branch:** `feat/phase-3-contact-center`  
**Status:** Implementing

## Scope
1. **DB Migration `c3c03f2e3a03`:** `agent_states`, `queues`, `queue_agents`, `dispositions`, `call_wrap_ups` — all with `organization_id NOT NULL`, indexed, and PostgreSQL RLS.
2. **Backend Contact Center & SSE Hub:** `api/services/contact_center/event_hub.py` (`Last-Event-ID` replay), `api/routes/contact_center.py` (agent states, queues, AI-to-human handoff, call controls, supervisor Listen/Whisper/Barge with RBAC + audit log, `/api/v1/cc/events` SSE).
3. **Frontend Persistent `SipProvider` & Live Contact Center:** Mount `SipProvider` in `ui/src/app/(workspace)/layout.tsx` (hotkeys `Alt+A/M/H/E`, persistent active-call dock) and build `ui/src/app/(workspace)/contact-center/page.tsx` matching UI Spec Section 6 Screen 4.
4. **Verification:** `pytest api/tests/test_phase3_contact_center.py`, `vitest`, `alembic heads`.
