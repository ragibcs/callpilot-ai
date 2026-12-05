# Workstream H7 Plan — Product Completeness, i18n (EN/BN), WCAG 2.1 AA, Persistent Softphone & Demo Seed

**Status:** Awaiting User Approval  
**Target Findings:** Local-only `EN`/`BN` switcher in `CallPilotAppShell.tsx`, `SipProvider` mounting in `ui/src/app/(workspace)/layout.tsx`, live workspace UI/API gaps observed in nginx logs (`/contact-center` / `/knowledge-base`), WCAG 2.1 AA & Bangla typography polish, loading/empty/error state audit, and idempotent Bangladesh demo seed script.

---

## 1. Root Cause & Gap Summary

1. **`EN`/`BN` Toggle Is Non-Functional State (`ui/src/components/layout/CallPilotAppShell.tsx`):**
   - `CallPilotAppShell` stores `const [locale, setLocale] = useState<"EN" | "BN">("EN")` locally without context propagation, `localStorage` persistence, `document.documentElement.lang` switching, or bilingual Bangla/English copy across navigation and core workspace pages.
2. **`SipProvider` Not Mounted at `(workspace)` Route Layout (`ui/src/app/(workspace)/layout.tsx`):**
   - `.agents/AGENTS.md` requires mounting `SipProvider` in `app/(workspace)/layout.tsx` so navigation never drops a live WebRTC call; currently `ui/src/app/(workspace)/layout.tsx` returns `<>{children}</>` bare while `SipProvider` sits in `AppLayout.tsx`.
3. **Live Workspace API/UI Mismatches & Loading/Empty/Error Audits:**
   - Recent `single-vm-nginx-1` logs showed live browser requests hitting `404` on `/api/v1/contact-center/queues`, `POST /api/v1/contact-center/agents/status`, and `/api/v1/knowledge-base/suggestions` (we will reconcile which routes moved or need aliases/fixes against the running backend).
   - Audit every `(workspace)` and billing/telephony/superadmin page for explicit loading skeletons, empty states, error banners with retry, non-color-only status pills, and Bangla `line-height: 1.6` (no clipped vowel signs) + WCAG 2.1 AA focus rings, landmarks, and keyboard navigation (`Skip to main content`).
4. **No Standalone Idempotent BD Demo Seed Script (`scripts/seed_callpilot_demo.py`):**
   - Operators and QA lack a reproducible seed script creating realistic BD tenant data (sample ORG_ADMIN/SUPERVISOR/AGENT/ANALYST accounts, E.164 `+880` customers, DND entries, FAQ knowledge base items, agent workflow, campaign, and sample BTRC CDRs) without touching production tenants.

---

## 2. Proposed Changes

1. **Real Persistent `EN`/`BN` i18n Provider (`ui/src/lib/i18n/` + `CallPilotAppShell.tsx`):**
   - Add a lightweight typed `I18nProvider` + `en`/`bn` dictionaries covering navigation labels, shell controls, status pills, common table states (`Loading / Empty / Retry`), and key workspace headings, persisted in `localStorage` (`callpilot.locale`), updating `<html lang="en"|"bn">` cleanly, and applying `leading-[1.6]` cleanly on Bangla text.
2. **Ensure Persistent `SipProvider` Across `(workspace)` Routes (`ui/src/app/(workspace)/layout.tsx` & `AppLayout.tsx`):**
   - Mount `SipProvider` safely (de-duplicating nested providers if already inside `AppLayout`) inside `ui/src/app/(workspace)/layout.tsx` so `useSipSoftphone()` is unconditionally available across every workspace page without unmounting on client navigation.
3. **Reconcile Workspace API Wiring + Loading/Empty/Error & WCAG 2.1 AA Audit (`ui/src/app/(workspace)/`, `api/routes/`):**
   - Check `/api/v1/contact-center/queues`, `/api/v1/contact-center/agents/status`, and `/api/v1/knowledge-base/suggestions` against registered FastAPI routes in `api/app.py` and fix any mismatched paths or missing handlers cleanly.
   - Audit `(workspace)` pages for WCAG 2.1 AA semantics (`aria-label` on icon buttons, `Skip to content` landmark, status badges with text labels not color alone) and consistent loading/empty/error states with tests.
4. **Idempotent Bangladesh Demo Seed Script (`scripts/seed_callpilot_demo.py`):**
   - Create an idempotent CLI script (`--reset` optional, never creates weak default passwords in committed code — uses CLI flag or generated/env-supplied password) runnable inside `callpilot-api:latest` against PG17 (`callpilot_app` RLS-aware session) to seed realistic Dhaka demo data cleanly.
5. **Vitest + Pytest Coverage & Rebuild Live `ui` Container:**
   - Add Vitest coverage for `I18nProvider` + `EN`/`BN` switching + `(workspace)/layout.tsx` persistent `SipProvider` + updated pages; add pytest coverage for fixed contact-center/KB API routes & idempotent demo seed; rebuild `single-vm-ui` and verify HTTP 200 on live pages.

---

## 3. Gate Verification Command (Post-Implementation)

```bash
npm --prefix ui run lint
./ui/node_modules/.bin/tsc -p ui/tsconfig.json --noEmit
npm --prefix ui run test -- --run
npm --prefix ui run build
# Plus rebuilt live UI + API health & H7 pytest suite against PG17 callpilot_app
```

Waiting for your `approve` to begin H7 implementation.
