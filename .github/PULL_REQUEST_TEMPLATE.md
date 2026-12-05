## Summary
Describe what this PR changes and which hardening/feature gate it addresses.

## Verification Checklist
- [ ] UI lint, TypeScript check, Vitest, and production Next.js build pass (`npm --prefix ui run lint && tsc --noEmit && npm --prefix ui run test -- --run && npm --prefix ui run build`)
- [ ] Backend tests pass against PostgreSQL 17 using non-superuser `callpilot_app` (`FORCE ROW LEVEL SECURITY` verified)
- [ ] Any new secrets/env keys added only as variable names in `.env.example`
- [ ] Applicable `docs/evidence/` or `docs/PROGRESS.md` updated cleanly
