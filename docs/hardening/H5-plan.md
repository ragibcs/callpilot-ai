# Workstream H5 Plan — Full Test Suite, UI Test/Lint/Build Fixes & GitHub Actions CI

**Status:** Awaiting User Approval  
**Target Findings:** Remaining High defects from H0 baseline — broken host/full backend pytest gate, failing `ui/` `vitest` / `eslint` / `tsc --noEmit` / `npm run build`, and missing CI pipeline enforcing gates on every PR.

---

## 1. Root Cause & Gap Summary

1. **Backend Full Pytest Suite (`api/tests/`):**
   - Running bare `.venv/bin/pytest api/tests/` fails collection on 276 items because host `.venv` uses Python 3.14 without `loudness` / `opentelemetry` wheels, while the production image (`single-vm-api`, Python 3.13) has every runtime dependency.
   - Additionally, after **H3** and **H4**, legacy Dograh unit tests (`test_telephony_routes.py`, `test_public_agent_routes.py`, `test_campaign_outbound_capacity.py`, `test_campaign_traffic_split.py`, and legacy MPS tests if impacted) need their mock `db_client` fixtures updated to provide consented numbers, active subscriptions, and valid calling windows (or align with H4 retired MPS hooks), without weakening any production guard.
2. **Frontend Tests, Lint, TypeScript & Next.js Build (`ui/`):**
   - `ui/src/components/softphone/__tests__/SipProvider.test.tsx`: `simple-import-sort/imports` lint error blocks BOTH `npm run lint` and `npm run build`.
   - `ui/src/app/campaigns/campaign-retry-form.test.tsx`: broken relative import `./new/page` after route restructuring -> fails both `vitest` and `tsc --noEmit`.
   - `ui/src/app/superadmin/page.test.tsx`: broken relative import `./page` after moving Super Admin under `(workspace)/superadmin/page.tsx` -> fails both `vitest` and `tsc --noEmit`.
   - `ui/src/app/tools/config.test.ts`: reads missing `docs/api-reference/openapi.json` -> fails `vitest`.
   - `ui/src/app/reports/page.csv.test.tsx`: TypeScript `TS2417` error mocking `URL.createObjectURL` -> fails `tsc --noEmit`.
3. **No GitHub Actions CI Pipeline:**
   - No `.github/workflows/ci.yml` exists to block merges on Alembic single-head, PostgreSQL 17 non-superuser RLS tests, backend pytest, UI lint/typecheck/vitest/build, or `easycallcenter365` license hygiene checks.

---

## 2. Proposed Changes

1. **Full Backend `pytest api/tests/` Execution & Reconciliation:**
   - Run the entire `api/tests/` suite inside the Python 3.13 production container (`single-vm-api` or a lightweight CI test Dockerfile/layer extending `api/Dockerfile` with `pytest`, `pytest-asyncio`, `aiosqlite` so both CI and local dev run identically).
   - Fix every real failure/incompatibility uncovered in `api/tests/`:
     - Update legacy Dograh route/campaign mock fixtures (`test_telephony_routes.py`, `test_public_agent_routes.py`, `test_campaign_outbound_capacity.py`, `test_campaign_traffic_split.py`) so their mock orgs stub consent + active subscription + calling window when testing downstream behavior (strictly test fixtures, zero production bypasses).
     - Reconcile any legacy Dograh MPS tests (`test_mps_*`, `test_verified_service_keys.py`, `test_workflow_run_billing.py`, `test_quota_service.py`) to either match the retired MPS behavior (`ENABLE_MPS = False`, local billing) or clearly verify the removal without leaving failing tests.
   - Verify 100% pass rate (zero failed, zero unexpected errors) across all backend test files + live PG17 non-superuser tests.
2. **Fix All `ui/` Vitest, ESLint, TypeScript & Next.js Build Failures:**
   - Fix `SipProvider.test.tsx` import ordering (and address `@next/next` warnings where trivial).
   - Fix import paths in `ui/src/app/campaigns/campaign-retry-form.test.tsx` (`../(workspace)/campaigns/new/page` or matching moved module path) and `ui/src/app/superadmin/page.test.tsx` (`../(workspace)/superadmin/page`).
   - Fix `ui/src/app/tools/config.test.ts` (generate/point to exported `openapi.json` schema or align path cleanly with repo OpenAPI export) and fix `URL.createObjectURL` typing in `ui/src/app/reports/page.csv.test.tsx`.
   - Run and pass all 4 frontend gates:
     - `npm --prefix ui run lint`
     - `./ui/node_modules/.bin/tsc -p ui/tsconfig.json --noEmit`
     - `npm --prefix ui run test -- --run`
     - `npm --prefix ui run build`
3. **Add Reproducible CI Workflow (`.github/workflows/ci.yml`):**
   - Postgres 17 (`pgvector/pgvector:pg17`) + Redis 7 service containers.
   - Run `01-callpilot-app-role.sh` non-superuser setup, `alembic heads` == 1, `alembic upgrade head`, full `pytest` suite (including real PG17 `callpilot_app` RLS tests), `ui` lint + tsc + vitest + production `next build`, and forbidden `easycallcenter365` license grep check.

---

## 3. Gate Verification Commands (Post-Implementation)

```bash
# Backend full suite + PG17 non-superuser RLS tests
APP_PASS=$(grep "^POSTGRES_APP_PASSWORD=" api/.env | cut -d= -f2-)
docker run --rm --network single-vm_internal -v "$(pwd):/app" -v "$(pwd)/.venv/lib/python3.14/site-packages:/host_sp:ro" -w /app -e PYTHONPATH=/app:/opt/venv/lib/python3.13/site-packages:/host_sp -e ENVIRONMENT=test -e CALLPILOT_PG_APP_TEST_URL="postgresql+asyncpg://callpilot_app:${APP_PASS}@postgres:5432/callpilot" -e DATABASE_URL="sqlite+aiosqlite:///:memory:" -e REDIS_URL="redis://redis:6379/0" single-vm-api /opt/venv/bin/python3 -m pytest -p no:langsmith api/tests/ -q --tb=short -W ignore

# Frontend gates
npm --prefix ui run lint
./ui/node_modules/.bin/tsc -p ui/tsconfig.json --noEmit
npm --prefix ui run test -- --run
npm --prefix ui run build
```

Waiting for your `approve` to begin H5 implementation.
