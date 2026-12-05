# Workstream H0 Plan — Reality Check (No Code Changes)

**Status:** Awaiting approval  
**Mode:** Read-only audit & live execution evidence capture (zero application code changes)

## 1. Objective
Establish an honest, reproducible ground-truth baseline of what currently boots, migrates, builds, lints, typechecks, and passes tests — and reconcile every claim in `docs/PROGRESS.md` as **proven**, **unproven**, or **false**.

## 2. Scope & Deliverables
- **Zero code modifications** to `api/`, `ui/`, `telephony/`, or `deploy/`.
- **Deliverables:**
  1. `docs/evidence/H0.md` — raw commands, exit codes, pass/fail counts, full defect list ranked by severity (`Critical / High / Medium / Low`), and a claim-by-claim reconciliation table for `docs/PROGRESS.md`.
  2. Honest status update to `docs/PROGRESS.md` (only if approved alongside H0, or deferred to H0 sign-off — will mark unproven claims explicitly).

## 3. Exact Gate Commands to Run (Upon Approval)

1. **Clean-database Alembic migration check (PostgreSQL 17 + pgvector):**
   - Spin up a fresh empty Postgres 17 + pgvector database (isolated test DB / container so existing local data is untouched).
   - Run:
     ```bash
     alembic -c api/alembic.ini heads
     DATABASE_URL="postgresql+asyncpg://..." alembic -c api/alembic.ini upgrade head
     ```
2. **Dev stack boot check:**
   - Check `uv run scripts/dev.py setup` & `uv run scripts/dev.py up` (or report exact error/missing dependency if `uv` / `dev.py` fails) and inspect live `deploy/single-vm/docker-compose.prod.yml` container health.
3. **Full Backend Test Suite (`api/`):**
   ```bash
   cd api && PYTHONPATH=.. ENVIRONMENT=test DATABASE_URL=sqlite+aiosqlite:///:memory: REDIS_URL=redis://localhost:6379/0 ../.venv/bin/pytest -v
   ```
   *(Capture total collected, passed, failed, skipped, and collection errors across ALL test files in `api/tests/`, not just the 7 phase files.)*
4. **Full Frontend Verification (`ui/`):**
   ```bash
   cd ui && npm test
   cd ui && npm run lint
   cd ui && npx tsc --noEmit
   cd ui && npm run build
   ```
5. **Security & Static Sanity Checks (Read-Only):**
   - Inspect DB connection user privileges (`rolsuper`, `rolbypassrls`) and `information_schema.columns` for tables with `organization_id` vs `pg_class.relrowsecurity` / `relforcerowsecurity`.
   - Grep for MPS remnants (`ENABLE_MPS`, `mps_billing`, `managed_model_services`, `MPS_API_URL`).
   - Grep for all `provider.initiate_call` / outbound call origins to confirm C3 scope.
   - Verify `easycallcenter365` has zero references in app code.

## 4. Exit Criteria for H0
- Every command above is executed and its raw output (exit code + summary/failures) is recorded in `docs/evidence/H0.md`.
- Every claim in `docs/PROGRESS.md` is classified as **proven**, **unproven**, or **false**.
- Ranked defect backlog (`C1–C4`, `H1–H5`, plus any newly discovered failures from full `pytest`, `npm test`, `lint`, `tsc`, `next build`, or `dev.py`) is documented to feed directly into **H1**.
