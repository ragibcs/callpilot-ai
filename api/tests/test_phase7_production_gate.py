"""Phase 7 Production Readiness & MVP Release Gate Automated Checks."""

import asyncio
import glob
from pathlib import Path

from scripts.load_test_sip_ai import run_concurrent_load_test

ROOT = Path(__file__).resolve().parents[2]


def test_env_example_contains_no_real_secrets():
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in env_example.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, val = stripped.split("=", 1)
        if key.endswith(("_ENFORCE", "_ENABLED", "_TTL")):
            continue
        if any(s in key for s in ("SECRET", "KEY", "PASSWD", "PASSWORD", "TOKEN")):
            assert val == "", f"Secret value must be empty in .env.example for {key}"


def test_all_callpilot_migrations_enable_postgres_rls():
    callpilot_migrations = sorted(
        glob.glob(str(ROOT / "api/alembic/versions/c[1-6]*_callpilot_*.py"))
    )
    assert len(callpilot_migrations) == 6
    for path in callpilot_migrations:
        txt = Path(path).read_text(encoding="utf-8")
        assert "ENABLE ROW LEVEL SECURITY" in txt, f"Missing RLS in {path}"
        assert "tenant_isolation_" in txt, f"Missing tenant policy in {path}"


def test_no_forbidden_easycallcenter365_references_in_app_code():
    for folder in ("api/routes", "api/services", "ui/src"):
        for p in (ROOT / folder).rglob("*"):
            if p.is_file() and p.suffix in {".py", ".ts", ".tsx"}:
                txt = p.read_text(encoding="utf-8", errors="ignore").lower()
                assert "easycallcenter365" not in txt, f"Forbidden reference in {p}"


def test_concurrent_load_harness_75_calls_passes_slo():
    result = asyncio.run(run_concurrent_load_test(75))
    assert result["completed"] == 75
    assert result["slo_passed"] is True
    assert result["median_latency_ms"] < 1200.0
