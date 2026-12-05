# Workstream H4 Plan — Billing Correctness & MPS Removal (C4 + H4 + H5)

**Status:** Awaiting User Approval  
**Target Findings:** `C4` (Critical — bKash & SSLCommerz server-side payment correctness/idempotency), `H4` (`subscription_plans` table as source of truth), `H5` (MPS dependency decoupling/removal & clean local quota/telemetry)

---

## 1. Root Cause & Gap Summary

1. **bKash & SSLCommerz Checkout/Callback Weaknesses (`C4`):**
   - `initiate_billing_checkout` (`api/routes/billing_superadmin.py`) does NOT persist a server-side `PENDING` `PaymentTransactionModel` row when creating an SSLCommerz or bKash checkout session.
   - `POST /billing/webhooks/bkash` currently trusts an undocumented `X-Bkash-Signature` header and reads `organization_id` and `plan_code` directly from the caller JSON body without amount/currency checks, without server-side bKash Execute/Query Payment verification, and falls back to literal `"bkash-tx"`.
   - `POST /billing/webhooks/sslcommerz` reads `value_a`/`value_b` directly, does not check `amount` / `currency == "BDT"` against the server-side pending transaction, and gates Validator API verification behind an opt-in env flag even in non-test/production.
2. **Hardcoded `PLANS` Dict Instead of `subscription_plans` Table (`H4`):**
   - `subscription_plans` exists in `api/db/models.py:2122`, yet `/billing/plans`, `/billing/usage`, `initiate_billing_checkout`, and `check_local_quota` read a hardcoded `PLANS` dict instead of DB rows.
3. **Remaining Dograh MPS Dependencies (`H5`):**
   - MPS code remains across `mps_billing.py`, `mps_service_key_client.py`, `dograh_account_connect.py`, `managed_model_services.py`, `quota_service.py`, `workflow_run_billing.py`, `service_keys.py`, and `organization_usage.py`.

---

## 2. Proposed Changes

1. **Alembic Migration + Pending Transaction Schema (`api/alembic/versions/` & `api/db/models.py`):**
   - Create a single linear migration after `c8b08f7e8a08`:
     - Seed `subscription_plans` (`starter`, `growth`, `enterprise`) idempotently (`ON CONFLICT (code) DO NOTHING`) and ensure `subscription_plans` is readable by `callpilot_app` (`GRANT SELECT` — global reference catalog).
     - Add `plan_code` (`String(32)`), `currency` (`String(8)`, default `'BDT'`), and `gateway_payment_id` (`String(128)`, nullable, indexed) columns to `payment_transactions`.
2. **DB-Backed Plans & Pending Transaction Lifecycle (`api/db/intelligence_billing_client.py` & `api/services/billing/bd_gateways.py`):**
   - Add `list_subscription_plans()` & `get_subscription_plan(plan_code)` reading active rows from `subscription_plans` (using `superadmin_session`/shared read or explicit non-tenant catalog read since `subscription_plans` is global, with local fallback helper only for pure offline unit tests).
   - Add `create_pending_payment_tx(org_id, *, gateway, external_tx_id, plan_code, subtotal_bdt, gateway_payment_id=None)` and `finalize_verified_payment_tx(external_tx_id, *, expected_gateway, paid_amount_bdt, currency="BDT", gateway_payment_id=None, mushak_bin=None)`:
     - Looks up server-side `PaymentTransactionModel` by `external_tx_id` / `gateway_payment_id` (`superadmin_session` for webhook lookup, then `tenant_session(tx.organization_id)` for invoice & subscription activation).
     - Rejects unknown `external_tx_id` (`404`), amount mismatch (`paid_amount_bdt != tx.amount_bdt`), or currency != `"BDT"` (`400`).
     - Transitions `PENDING -> VERIFIED` atomically, activates/upgrades `org_subscriptions`, and creates the `InvoiceModel` row idempotently (replays of an already `VERIFIED` transaction return the existing TX + invoice without duplicate writes).
3. **Real bKash Tokenized Checkout & SSLCommerz Server-Side Verification (`api/routes/billing_superadmin.py`):**
   - `POST /billing/checkout`: always persist `PENDING` `PaymentTransactionModel` (storing `tran_id`, `plan_code`, `amount_bdt`, `vat_bdt`, `gateway_payment_id=paymentID` from bKash Create).
   - **bKash Callback / Webhook (`POST /billing/webhooks/bkash` and `GET /billing/bkash/callback`):**
     - Accept `paymentID` + `status` (or `trxID`), locate the server-side `PENDING` `payment_transactions` row by `gateway_payment_id` / `merchantInvoiceNumber`, grant token and call bKash `POST /tokenized/checkout/execute` (and fallback `POST /tokenized/checkout/payment/status` query on ambiguous/completed state), verify `transactionStatus == "Completed"`, `float(amount) == tx.amount_bdt`, `currency == "BDT"`, and finalize using **server-side** `tx.organization_id` & `tx.plan_code` (never trusting request-body `org_id` / `plan_code` / `"bkash-tx"` fallback!).
   - **SSLCommerz IPN (`POST /billing/webhooks/sslcommerz`):**
     - Verify MD5 `verify_sign`, enforce SSLCommerz Validation API (`validationserverAPI.php`) whenever `ENVIRONMENT != "test"` or `SSLCOMMERZ_STORE_ID` is configured, check `amount`, `currency == "BDT"`, `tran_id`, and finalize strictly from the server-side `PENDING` transaction (preserving backward compatibility for valid form IPN verification).
4. **MPS Decoupling / Removal (`H5`):**
   - Remove runtime MPS HTTP calls and dead MPS service wiring from `quota_service.py`, `workflow_run_billing.py`, `organization_bootstrap.py`, `dograh_account_connect.py` (retiring `/user/dograh` & MPS connect/billing endpoints cleanly or returning explicit 410/removed local billing status), `mps_billing.py`, `mps_service_key_client.py`, and `managed_model_services.py` (`ENABLE_MPS` removed or replaced by local `CallPilot` catalog/quota), keeping `api/constants.py` and Pipecat/LLM model configuration clean with zero outbound `mps.dograh.com` calls.
5. **Tests (`api/tests/test_h4_billing_mps.py` + updates to `test_hardening_integration.py` / `test_phase6_billing_superadmin.py`):**
   - Test DB-backed `subscription_plans` listing/checkout/quota checks on real PostgreSQL 17 as `callpilot_app`.
   - Test bKash Execute + Query Payment verification, amount/currency mismatch rejection (`400`), forged `organization_id`/`plan_code` ignored, and replay idempotency (1 TX, 1 invoice).
   - Test SSLCommerz pending TX -> IPN + Validator API -> verified & replay idempotency.
   - Assert zero active `mps_billing` / `mps_service_key_client` runtime calls across boot, quota, and workflow execution.

---

## 3. Gate Verification Command (Post-Implementation)

```bash
APP_PASS=$(grep "^POSTGRES_APP_PASSWORD=" api/.env | cut -d= -f2-)
docker run --rm --network single-vm_internal -v "$(pwd):/app" -v "$(pwd)/.venv/lib/python3.14/site-packages:/host_sp:ro" -w /app -e PYTHONPATH=/app:/opt/venv/lib/python3.13/site-packages:/host_sp -e ENVIRONMENT=test -e CALLPILOT_PG_APP_TEST_URL="postgresql+asyncpg://callpilot_app:${APP_PASS}@postgres:5432/callpilot" -e DATABASE_URL="sqlite+aiosqlite:///:memory:" -e REDIS_URL="redis://redis:6379/0" single-vm-api /opt/venv/bin/python3 -m pytest -p no:langsmith api/tests/test_h4_billing_mps.py api/tests/test_phase6_billing_superadmin.py api/tests/test_phase1_foundation.py api/tests/test_h1_tenant_isolation_pg.py api/tests/test_h2_call_control_esl.py api/tests/test_h3_compliance_dial_guard.py api/tests/test_hardening_integration.py -v --tb=short -o log_cli=false -W ignore
```

Waiting for your `approve` to begin H4 implementation.
