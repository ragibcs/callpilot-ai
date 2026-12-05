# CallPilot AI: Project Rules

## Mission
Build CallPilot AI: a multi-tenant AI voice calling + human contact center SaaS for
Bangladesh (Bangla, English, Banglish). Source of truth, in priority order:
1. docs/CALLPILOT_IMPLEMENTATION_PLAN.md (architecture, DB, API, roadmap, acceptance)
2. docs/CALLPILOT_UI_UX_SPEC.md (screens, design tokens, components, RBAC)
3. docs/design/ (visual reference for layout and tone — exported HTML design canvas screens)
If these conflict, stop and ask. Never silently deviate.

## Architecture (do not change without approval)
- Foundation: fork/bootstrap from dograh-main (FastAPI, Python 3.13, PostgreSQL 17 + pgvector,
  Redis 7 + ARQ, MinIO, Next.js 15, React 19, Pipecat). Node 24.
- Telephony edge: FreeSWITCH + Coturn as a separate container under telephony/freeswitch/.
  Adapt ai-native-callcenter-main/freeswitch/ (Apache 2.0). Do NOT import its Go code.
- Aiva-main (MIT): port callerMemory, insights, faqSuggest, slots logic to Python only.
- agents-main (LiveKit): reference only. Do not add LiveKit.
- easycallcenter365-master: FORBIDDEN. Proprietary license. Never read, copy, or adapt it.
- Replace Dograh's external MPS dependencies (KB parsing, billing) with local implementations.

## Non-negotiable engineering rules
1. Every tenant table has organization_id UUID NOT NULL, indexed, plus Postgres RLS.
   Every repository method takes organization_id from verified auth context.
2. Five roles enforced on EVERY endpoint and UI action: SUPER_ADMIN, ORG_ADMIN, SUPERVISOR,
   AGENT, ANALYST. Never rely on hiding UI alone.
3. All phone numbers are E.164 (+880...) via the `phonenumbers` library.
4. Never log or commit secrets. Env var NAMES only in .env.example. Encrypt SIP and provider
   credentials at rest (AES-256-GCM).
5. DND and consent checks happen server-side BEFORE any outbound dial. No bypass flag.
6. Recording disclosure plays before any recorded call. Retention lock >= 180 days.
7. Audit log every recording download, export, role change, DND change, impersonation.
8. Dates use Asia/Dhaka by default; money is BDT (৳) with USD secondary.
9. Use Alembic migrations only; never edit the DB by hand. Never rewrite applied migrations.
10. Generate the TypeScript API client with @hey-api/openapi-ts; do not hand-write API types.

## Frontend rules
- Follow the UI/UX spec design tokens exactly (teal #0F766E primary, indigo #4F46E5 for AI,
  Slate neutrals; Inter + Hind Siliguri + JetBrains Mono). WCAG 2.1 AA.
- Mount SipProvider in app/(workspace)/layout.tsx so navigation never drops a live call.
- Bangla text uses line-height 1.6; never clip vowel signs.
- Status is never color-only; always pair with a text label.
- Every list/table/chart has loading, empty, and error states.

## Workflow rules
- Work one phase at a time. Do not start the next phase until the gate passes.
- Before coding a phase: write a short plan to docs/phases/phase-N-plan.md and wait for my OK.
- Small commits, conventional messages. Never push or force-push without being asked.
- Write tests with the code (pytest, vitest). A phase is not done with failing or missing tests.
- When unsure about a Bangladesh telecom, legal, or payment detail, say so and ask. Do not invent.
- Never claim something works unless you ran it and saw the result. Report real output.
- Prefer the simplest thing that satisfies the plan. No speculative features (see "Deferred").

## Deferred (do NOT build in MVP)
Predictive dialer, omnichannel chat, native CRM OAuth connectors, voice cloning,
real-time AI supervisor coaching, multi-region FreeSWITCH clustering, LiveKit.

## Hardening mode (applies until the release gate is signed off)
- Evidence over claims. Never write "verified" unless you ran it and pasted the command and output
  into docs/evidence/<workstream>.md. Update docs/PROGRESS.md honestly, including what is NOT done.
- Fix root causes. Every bug fix ships with a regression test that fails before the fix.
- Security fixes come first, then correctness, then polish. Do not start polish while a
  Critical or High finding is open.
- Do not add features beyond the plan. Do not weaken or delete a test to make it pass.
- One workstream at a time. Write docs/hardening/<ID>-plan.md, wait for my approval, then implement.
- Tenant data safety: any change touching DB roles, RLS, migrations, or call control must be
  tested against real PostgreSQL 17 using a NON-superuser application role.
