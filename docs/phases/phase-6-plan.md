# Phase 6 Plan — SaaS Billing (BDT / SSLCommerz / bKash) & Super Admin

**Phase:** 6 of 7  
**Branch:** `feat/phase-6-billing-superadmin`  
**Status:** Implementing

## Scope
1. **DB Migration `c6f06f5e6a06`:** `subscription_plans`, `org_subscriptions`, `payment_transactions`, `invoices` (BDT/VAT Mushak-6.3, encrypted `bkash_agreement_id`, PostgreSQL RLS).
2. **Backend BD Billing & Super Admin:** `api/services/billing/bd_gateways.py` (SSLCommerz & bKash Tokenized Checkout signature verification, BDT/USD plans, 15% VAT/Mushak invoices) + `api/routes/billing_superadmin.py` (webhooks, `SUPER_ADMIN` suspend & audited impersonation, platform health).
3. **Frontend UI:** Settings → Billing (`/settings/billing`, BDT `৳` primary / USD secondary) & Super Admin Console (`/superadmin`).
4. **Verification:** `pytest api/tests/test_phase6_billing_superadmin.py` + `alembic heads`.
