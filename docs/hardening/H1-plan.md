# Workstream H1 Plan — Tenant Isolation & Data Safety (C1 + H5 Org-ID Memo)

**Status:** Awaiting your approval before any code changes  
**Addresses:** Critical Finding **C1** (RLS bypass as superuser, 18 unprotected tenant tables, fail-open DB/Redis ports & default passwords) + **H5 Decision Memo** (Integer vs UUID `organization_id`)

---

## 1. Decision Memo: Integer vs UUID `organization_id` (H5)
- **Plan vs Current Code:** `docs/CALLPILOT_IMPLEMENTATION_PLAN.md` specifies `organization_id UUID`, whereas Dograh's base schema and 45+ existing migrations/models use `organizations.id INTEGER PRIMARY KEY` (`organizations.public_uuid UUID` was added in `c1a01f0e1a01` for external APIs/URLs).
- **Recommendation:** **Keep internal `organizations.id INTEGER` FK + `organizations.public_uuid UUID` external identifier.** Changing PK/FK types across 45+ tables and Alembic revisions would break every foreign key and require rewriting historical migrations (prohibited by `.agents/AGENTS.md`). Instead, expose `public_uuid` at external tenant boundaries (webhooks, share links, S3 prefixes if desired, public API responses) and enforce strict integer tenant isolation inside Postgres RLS (`app.current_org_id`) so enumeration yields HTTP `403`/`404` and 0 rows.
- *Please confirm in your approval reply whether you accept keeping integer internal PKs + opaque `public_uuid` externally.*

---

## 2. Concrete Changes Planned in H1

### 2.1 Least-Privilege Non-Superuser DB Role (`NOSUPERUSER NOBYPASSRLS`)
1. **Separate Migration vs App DB Credentials:**
   - Migrations (`migrate` service / `alembic`) connect as the schema owner (`DATABASE_MIGRATION_URL` / `POSTGRES_USER`, e.g., `callpilot`).
   - Application runtime (`api`, `worker`, `campaign-orchestrator`, `esl-listener`) connects via `DATABASE_URL` as a non-superuser role `callpilot_app` (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`), which is **not** the table owner.
2. **Postgres Init & Setup Scripts:**
   - Update `deploy/single-vm/postgres-init/01-callpilot-app-role.sql` to accept password via env/entrypoint or template initialization script so no fixed password is needed at runtime, and grant `SELECT, INSERT, UPDATE, DELETE` on all tables + `USAGE, SELECT` on all sequences in schema `public` to `callpilot_app`.
   - Update `deploy/single-vm/deploy.sh`, `deploy/single-vm/docker-compose.prod.yml`, `docker-compose.yaml`, `deploy/helm/dograh/templates/`, and `.env.example` so `DATABASE_MIGRATION_URL` runs Alembic migrations and `DATABASE_URL` uses `callpilot_app`.
   - Support `DATABASE_MIGRATION_URL` in `api/alembic/env.py` (falling back to `DATABASE_URL`).

### 2.2 Extend Fail-Closed RLS + `FORCE ROW LEVEL SECURITY` to ALL Tenant Tables
Based on H0's live `information_schema.columns` audit, **18 tenant tables** currently lack RLS:
- `agent_triggers`, `embed_tokens`, `external_credentials`, `folders`, `integrations`, `knowledge_base_chunks`, `model_configurations`, `organization_configurations`, `organization_usage_cycles`, `organization_users`, `provider_connections`, `telephony_configurations`, `telephony_phone_numbers`, `tool_mutation_receipts`, `tools`, `webhook_deliveries`, `workflow_builder_runs`, `workflow_recordings`.
- **New Alembic Migration (`c8b08f7e8a08_callpilot_h1_rls_all_tenant_tables.py`):**
  - Enable `ALTER TABLE <tbl> ENABLE ROW LEVEL SECURITY;` and `ALTER TABLE <tbl> FORCE ROW LEVEL SECURITY;` on all 18 missing tables, with fail-closed `tenant_isolation_<tbl>` policies (`organization_id::text = current_setting('app.current_org_id', true) OR current_setting('app.is_superadmin', true) = 'true'`).
  - Also verify/re-assert `GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO callpilot_app;` and `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO callpilot_app;` safely inside an idempotent block if role `callpilot_app` exists.

### 2.3 Tenant-Scoped DB Client Audit (`api/db/` & `api/services/auth/depends.py`)
- Audit all repositories called by `api` when running under `callpilot_app` (`NOBYPASSRLS`):
  - Ensure `db_client` methods that inspect/lookup auth (`get_user_by_email`, `get_user_by_id`, `create_user_with_email`, `create_organization`, `add_user_to_organization` on `organization_users`, `get_member_by_user` during `/auth/login`, `/auth/signup`, `get_auth_context`) run inside `superadmin_session()` ONLY for auth bootstrap / cross-org membership resolution, while every tenant-scoped endpoint/repository method (`workflows`, `knowledge_base_chunks`, `tools`, `integrations`, `organization_configurations`, `organization_usage_cycles`, `telephony_configurations`, etc.) uses `self.tenant_session(organization_id)`!
  - Fix Redis key namespacing audit for any shared cache/SSE/rate-limit keys (ensure `org_id` prefix is always present).
  - Verify FreeSWITCH context / dialplan variable scoping (`callpilot_org_id`) and MinIO S3 prefix enforcement (`{organization_id}/...`).

### 2.4 Eliminate Default Passwords & Unnecessary Public Ports
- Remove hardcoded fallback passwords (`:-callpilot_dev_pass`, `:-callpilot_redis_pass`, `:-minioadmin`, `:-redissecret`, `:-ClueCon`, `:-callpilot-turn-secret`) in `deploy/single-vm/docker-compose.prod.yml` and replace with `${VAR:?VAR required}` fail-fast checks (generated by `deploy/single-vm/deploy.sh` or `scripts/setup` with `openssl rand`).
- In root `docker-compose.yaml`: stop publishing PostgreSQL (`5432`) and Redis (`6379`) on `0.0.0.0` (bind `127.0.0.1` only when local debugging profile/vars request it, or keep `internal` network only by default). Require Redis password auth & support TLS (`rediss://`) via `REDIS_URL`.

---

## 3. Files to Create / Modify
- `api/alembic/versions/c8b08f7e8a08_callpilot_h1_rls_all_tenant_tables.py` (new migration)
- `api/alembic/env.py` (support `DATABASE_MIGRATION_URL`)
- `api/db/base_client.py` + `api/db/*_client.py` (audit & ensure `tenant_session(organization_id)` on all 18 newly-RLS'd tables, and `superadmin_session()` strictly for auth/signup bootstrap)
- `deploy/single-vm/postgres-init/01-callpilot-app-role.sql`
- `deploy/single-vm/docker-compose.prod.yml`, `deploy/single-vm/deploy.sh`, `docker-compose.yaml`, `deploy/helm/dograh/values.yaml` / `templates/secret.yaml` / `templates/internal-postgres.yaml`, `.env.example`
- `api/tests/test_h1_tenant_isolation_pg.py` (real PostgreSQL 17 integration tests connecting as non-superuser `callpilot_app`)

---

## 4. Planned Tests & Exact Gate Commands

### 4.1 Real PostgreSQL 17 Integration Tests (`api/tests/test_h1_tenant_isolation_pg.py`)
1. Schema completeness test: queries `information_schema.columns` vs `pg_class` on real PG17 — **fails if ANY table containing `organization_id` lacks `relrowsecurity = true`, `relforcerowsecurity = true`, or a `tenant_isolation_*` policy**.
2. Role privilege test: verifies the runtime connection (`DATABASE_URL`) is NOT a superuser (`rolsuper = false`, `rolbypassrls = false`) and is NOT the table owner.
3. Cross-tenant isolation test as `callpilot_app`:
   - Creates Org A and Org B records across representative & newly-RLS'd tables (including `knowledge_base_chunks` / pgvector query, `workflows`, `customers`, `call_detail_records`, `telephony_configurations`, `organization_usage_cycles`).
   - Asserts queries with unset `app.current_org_id` return **0 rows** and fail writes (fail-closed).
   - Asserts Org A `tenant_session(org_a)` cannot `SELECT`, `UPDATE`, or `DELETE` Org B rows.
   - Asserts Redis key helper rejects/namespaces per `organization_id` and MinIO object key builder rejects cross-tenant `../` or foreign-org prefix access.

### 4.2 Gate Commands to Run After Implementation
```bash
# 1. Clean PG17 Alembic head & migration up/down test
alembic -c api/alembic.ini heads
alembic -c api/alembic.ini upgrade head

# 2. Live PG17 H1 non-superuser tenant isolation + Phase 1-7 tests
PYTHONPATH=. ENVIRONMENT=test DATABASE_URL="postgresql+asyncpg://callpilot_app:...@127.0.0.1:..." REDIS_URL="redis://..." pytest api/tests/test_h1_tenant_isolation_pg.py api/tests/test_phase1_foundation.py ... -v

# 3. Compose validation (no missing vars when .env supplied, fails cleanly without insecure defaults)
docker compose -f deploy/single-vm/docker-compose.prod.yml --env-file api/.env config --quiet
docker compose -f docker-compose.yaml config --quiet
```

**Waiting for your approval on `H1-plan.md` (and confirmation of the H5 Integer+UUID decision) before starting H1.**
