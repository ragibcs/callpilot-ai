"""H8 Hardening Tests: OWASP Edge Controls, Secret/License Hygiene, Auth Isolation & Ops Readiness."""

from pathlib import Path
import re

from fastapi.testclient import TestClient

from api.app import app

REPO_ROOT = Path(__file__).resolve().parents[2]
SCAN_DIRS = ("api", "ui/src", "deploy", "scripts", "telephony")
SKIP_DIR_NAMES = {"node_modules", ".next", "__pycache__", ".venv", ".pytest_cache", ".git"}


def test_1_nginx_hardening_and_backup_scripts_present():
    nginx_conf = (REPO_ROOT / "deploy" / "single-vm" / "nginx.conf").read_text(encoding="utf-8")
    assert "server_tokens off;" in nginx_conf
    assert "limit_req_zone" in nginx_conf
    assert "location ^~ /api/v1/auth/" in nginx_conf
    assert "limit_req_status 429;" in nginx_conf
    assert 'X-Frame-Options "DENY"' in nginx_conf
    assert 'X-Content-Type-Options "nosniff"' in nginx_conf
    assert "Permissions-Policy" in nginx_conf
    assert "Cross-Origin-Opener-Policy" in nginx_conf

    backup_sh = (REPO_ROOT / "deploy" / "backup" / "pg_minio_backup.sh").read_text(encoding="utf-8")
    assert "pg_dump" in backup_sh
    assert "pg_restore" in backup_sh
    assert "relforcerowsecurity" in backup_sh

    fw_sh = (REPO_ROOT / "deploy" / "security" / "sip_firewall.sh").read_text(encoding="utf-8")
    assert "8021" in fw_sh


def test_2_repo_license_and_secret_hygiene():
    """Verify zero tracked source references to forbidden codebases or hardcoded private keys/tokens."""
    secret_patterns = [
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"\bsk_live_[A-Za-z0-9]{16,}"),
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    ]
    forbidden_hits: list[str] = []
    for scan_dir in SCAN_DIRS:
        root = REPO_ROOT / scan_dir
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if not p.is_file() or any(part in SKIP_DIR_NAMES for part in p.parts):
                continue
            rel = str(p.relative_to(REPO_ROOT))
            if "test_" in rel or ".env" in rel or p.suffix in {".pem", ".svg", ".wav", ".png", ".pyc"}:
                continue
            if p.stat().st_size > 512_000:
                continue
            content = p.read_text(encoding="utf-8", errors="ignore")
            if "easycallcenter365" in content.lower():
                forbidden_hits.append(f"forbidden license mention in {rel}")
            for pat in secret_patterns:
                if pat.search(content):
                    forbidden_hits.append(f"secret pattern match in {rel}")
    assert forbidden_hits == [], f"Hygiene failures: {forbidden_hits}"


def test_3_protected_endpoints_reject_unauthenticated_requests():
    """Verify sensitive endpoints never allow anonymous access."""
    client = TestClient(app)
    protected = [
        ("GET", "/api/v1/calls"),
        ("GET", "/api/v1/crm/customers"),
        ("GET", "/api/v1/telephony/bd/trunks"),
        ("GET", "/api/v1/cc/queues"),
        ("GET", "/api/v1/billing/usage"),
        ("GET", "/api/v1/superadmin/health"),
        ("GET", "/api/v1/settings/env"),
        ("GET", "/api/v1/turn/credentials"),
    ]
    for method, path in protected:
        resp = client.request(method, path)
        assert resp.status_code in (401, 403), f"{method} {path} returned {resp.status_code}"
