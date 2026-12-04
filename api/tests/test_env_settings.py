"""Tests for SUPER_ADMIN-only .env settings manager: RBAC, masking, allowlist, injection guard & audit log."""

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes.env_settings import router as env_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context


def _app_for(role: Role) -> FastAPI:
    app = FastAPI()
    app.include_router(env_router, prefix="/api/v1")
    ctx = AuthContext(
        user=SimpleNamespace(id=1, email="sa@callpilot.bd", selected_organization_id=1),
        organization_id=1,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app.dependency_overrides[get_auth_context] = lambda: ctx
    return app


@pytest.mark.parametrize(
    "role",
    [Role.ORG_ADMIN, Role.SUPERVISOR, Role.AGENT, Role.ANALYST],
)
def test_non_superadmin_rejected_from_env_settings(role):
    client = TestClient(_app_for(role))
    assert client.get("/api/v1/settings/env").status_code == 403
    assert (
        client.patch(
            "/api/v1/settings/env",
            json={"updates": {"AZURE_SPEECH_REGION": "southeastasia"}},
        ).status_code
        == 403
    )


def test_superadmin_env_edit_masks_secrets_blocks_injection_and_audits(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("# Keep this comment\nDATABASE_URL=postgres://untouched\n", encoding="utf-8")
    monkeypatch.setenv("CALLPILOT_ENV_FILE", str(env_file))

    client = TestClient(_app_for(Role.SUPER_ADMIN))
    mock_audit = AsyncMock()

    with patch("api.routes.env_settings.db_client.create_audit_log", mock_audit):
        # 1. Disallowed key rejected
        r_bad_key = client.patch(
            "/api/v1/settings/env",
            json={"updates": {"DATABASE_URL": "postgres://hijack"}},
        )
        assert r_bad_key.status_code == 422

        # 2. Newline injection rejected
        r_inj = client.patch(
            "/api/v1/settings/env",
            json={"updates": {"DEEPGRAM_API_KEY": "valid\nEVIL_KEY=1"}},
        )
        assert r_inj.status_code == 422

        # 3. Valid update succeeds, writes .env atomically, masks secret on read, audits key names only
        r_ok = client.patch(
            "/api/v1/settings/env",
            json={
                "updates": {
                    "DEEPGRAM_API_KEY": "dg_super_secret_value",
                    "AZURE_SPEECH_REGION": "southeastasia",
                }
            },
        )
        assert r_ok.status_code == 200
        body = r_ok.json()
        assert body["updated_keys"] == ["AZURE_SPEECH_REGION", "DEEPGRAM_API_KEY"]

        # Verify secret is NEVER returned in plaintext
        fields_by_key = {f["key"]: f for f in body["fields"]}
        assert fields_by_key["DEEPGRAM_API_KEY"]["is_set"] is True
        assert fields_by_key["DEEPGRAM_API_KEY"]["value"] == "••••••••"
        assert "dg_super_secret_value" not in str(body)
        assert fields_by_key["AZURE_SPEECH_REGION"]["value"] == "southeastasia"

        # Verify .env preserves existing comment & unrelated keys
        written = env_file.read_text(encoding="utf-8")
        assert "# Keep this comment" in written
        assert "DATABASE_URL=postgres://untouched" in written
        assert "DEEPGRAM_API_KEY=dg_super_secret_value" in written
        assert os.environ.get("AZURE_SPEECH_REGION") == "southeastasia"

        # Verify audit log recorded ONLY key names, NEVER secret value
        mock_audit.assert_awaited_once()
        audit_kwargs = mock_audit.await_args.kwargs
        assert audit_kwargs["action"] == "settings.env_updated"
        assert audit_kwargs["metadata_json"] == {
            "updated_keys": ["AZURE_SPEECH_REGION", "DEEPGRAM_API_KEY"]
        }
        assert "dg_super_secret_value" not in str(audit_kwargs)
