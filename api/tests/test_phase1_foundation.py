"""Phase 1 Foundation Gate Tests: MPS decoupling, tenant isolation, 5-role RBAC, audit logs, crypto & E.164."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.constants import ENABLE_MPS, MPS_API_URL
from api.routes.org_admin import router as org_admin_router
from api.services.auth.rbac import AuthContext, Role, get_auth_context
from api.services.mps_billing import ensure_hosted_mps_billing_account_v2, ensure_signup_grant
from api.services.organization_bootstrap import ensure_organization_bootstrapped
from api.services.quota_service import authorize_workflow_run_start
from api.services.workflow_run_billing import report_workflow_run_platform_usage
from api.utils.crypto import decrypt_secret, encrypt_secret
from api.utils.phone import normalize_phone_e164


# ---------------------------------------------------------------------------
# 1. Zero MPS calls by default
# ---------------------------------------------------------------------------


def test_mps_disabled_by_default():
    assert ENABLE_MPS is False
    assert MPS_API_URL == ""


@pytest.mark.asyncio
async def test_zero_mps_http_calls_on_boot_and_quota():
    with patch("api.services.mps_service_key_client.httpx.AsyncClient") as mock_http:
        assert await ensure_organization_bootstrapped(1, created_by="user_1") is True
        assert await ensure_hosted_mps_billing_account_v2(1, created_by="user_1") is None
        await ensure_signup_grant(1, created_by="user_1")
        await report_workflow_run_platform_usage(SimpleNamespace(id=1, is_completed=True))
        quota = await authorize_workflow_run_start(workflow_id=10, organization_id=1)
        assert quota.has_quota is True
        mock_http.assert_not_called()


# ---------------------------------------------------------------------------
# 2. AES-256-GCM credential encryption & Bangladesh E.164 normalization
# ---------------------------------------------------------------------------


def test_aes_256_gcm_roundtrip():
    token = encrypt_secret("sip-secret-bd-iptsp", key_material="test-master-key-32-bytes")
    assert token != "sip-secret-bd-iptsp"
    assert decrypt_secret(token, key_material="test-master-key-32-bytes") == "sip-secret-bd-iptsp"


def test_bangladesh_e164_phone_normalization():
    assert normalize_phone_e164("01712345678") == "+8801712345678"
    assert normalize_phone_e164("+880 1819-221144") == "+8801819221144"
    with pytest.raises(ValueError):
        normalize_phone_e164("12345")


# ---------------------------------------------------------------------------
# 3. 5-Role RBAC Matrix, Org A vs Org B Tenant Isolation, and Audit Logs
# ---------------------------------------------------------------------------


class InMemoryRBACStore:
    """In-memory multi-tenant store mirroring RBACClient's organization_id scoping."""

    def __init__(self):
        self.orgs = {
            1: SimpleNamespace(
                id=1, name="Meghna Bank", industry="Bank / MFS", timezone="Asia/Dhaka",
                default_language="bn-BD", onboarding_completed_at=None,
            ),
            2: SimpleNamespace(
                id=2, name="Padma Clinic", industry="Hospital / Clinic", timezone="Asia/Dhaka",
                default_language="bn-BD", onboarding_completed_at=None,
            ),
        }
        self.users = {
            10: SimpleNamespace(id=10, email="admin@org1.bd", selected_organization_id=1),
            20: SimpleNamespace(id=20, email="admin@org2.bd", selected_organization_id=2),
        }
        from datetime import UTC, datetime

        self.members = [
            SimpleNamespace(
                id=101, organization_id=1, user_id=10, user=self.users[10],
                role="ORG_ADMIN", skills=[], sip_extension="1001", is_active=True,
                created_at=datetime.now(UTC),
            ),
            SimpleNamespace(
                id=201, organization_id=2, user_id=20, user=self.users[20],
                role="ORG_ADMIN", skills=[], sip_extension="2001", is_active=True,
                created_at=datetime.now(UTC),
            ),
        ]
        self.audit_logs = []
        self._next_id = 300

    async def list_organization_members(self, organization_id: int):
        return [m for m in self.members if m.organization_id == organization_id]

    async def get_member_by_id(self, organization_id: int, member_id: int):
        return next(
            (m for m in self.members if m.organization_id == organization_id and m.id == member_id),
            None,
        )

    async def get_user_by_email(self, email: str):
        return next((u for u in self.users.values() if u.email == email), None)

    async def create_user_with_email(self, email: str, password_hash: str, name=None):
        self._next_id += 1
        u = SimpleNamespace(id=self._next_id, email=email, selected_organization_id=None)
        self.users[u.id] = u
        return u

    async def add_user_to_organization(self, user_id: int, organization_id: int):
        return None

    async def update_user_selected_organization(self, user_id: int, organization_id: int):
        self.users[user_id].selected_organization_id = organization_id

    async def upsert_organization_member(
        self, organization_id: int, user_id: int, *, role="ORG_ADMIN", skills=None, sip_extension=None, is_active=True
    ):
        from datetime import UTC, datetime

        self._next_id += 1
        m = SimpleNamespace(
            id=self._next_id, organization_id=organization_id, user_id=user_id,
            user=self.users[user_id], role=role, skills=skills or [],
            sip_extension=sip_extension, is_active=is_active, created_at=datetime.now(UTC),
        )
        self.members.append(m)
        return m

    async def update_organization_member(
        self, organization_id: int, member_id: int, *, role=None, skills=None, sip_extension=None, is_active=None
    ):
        m = await self.get_member_by_id(organization_id, member_id)
        if m is None:
            return None
        if role is not None:
            m.role = role
        if skills is not None:
            m.skills = skills
        if sip_extension is not None:
            m.sip_extension = sip_extension
        if is_active is not None:
            m.is_active = is_active
        return m

    async def update_organization_onboarding(
        self, organization_id: int, *, name=None, industry=None, timezone=None, default_language=None, mark_completed=False
    ):
        from datetime import UTC, datetime

        org = self.orgs.get(organization_id)
        if org is None:
            return None
        if name:
            org.name = name
        if industry:
            org.industry = industry
        if timezone:
            org.timezone = timezone
        if default_language:
            org.default_language = default_language
        if mark_completed:
            org.onboarding_completed_at = datetime.now(UTC)
        return org

    async def create_audit_log(self, organization_id: int, **kwargs):
        from datetime import UTC, datetime

        self._next_id += 1
        entry = SimpleNamespace(
            id=self._next_id,
            organization_id=organization_id,
            actor_user_id=kwargs.get("actor_user_id"),
            actor=self.users.get(kwargs.get("actor_user_id")),
            actor_role=kwargs.get("actor_role"),
            action=kwargs["action"],
            resource_type=kwargs["resource_type"],
            resource_id=kwargs.get("resource_id"),
            metadata_json=kwargs.get("metadata_json") or {},
            ip_address=kwargs.get("ip_address"),
            created_at=datetime.now(UTC),
        )
        self.audit_logs.append(entry)
        return entry

    async def list_audit_logs(self, organization_id: int, *, action=None, limit=50, offset=0):
        rows = [a for a in self.audit_logs if a.organization_id == organization_id]
        if action:
            rows = [a for a in rows if a.action == action]
        return rows[offset : offset + limit]


def _make_app(ctx: AuthContext) -> FastAPI:
    app = FastAPI()
    app.include_router(org_admin_router, prefix="/api/v1")
    app.dependency_overrides[get_auth_context] = lambda: ctx
    return app


@pytest.mark.parametrize(
    "role,can_list_members,can_invite,can_audit",
    [
        (Role.SUPER_ADMIN, True, True, True),
        (Role.ORG_ADMIN, True, True, True),
        (Role.SUPERVISOR, True, False, False),
        (Role.AGENT, False, False, False),
        (Role.ANALYST, False, False, True),
    ],
)
def test_rbac_matrix_five_roles(role, can_list_members, can_invite, can_audit):
    store = InMemoryRBACStore()
    ctx = AuthContext(
        user=store.users[10],
        organization_id=1,
        role=role,
        is_superadmin=(role == Role.SUPER_ADMIN),
        ip_address="127.0.0.1",
    )
    app = _make_app(ctx)
    client = TestClient(app)

    with patch("api.routes.org_admin.db_client", store):
        r_list = client.get("/api/v1/org/members")
        assert r_list.status_code == (200 if can_list_members else 403)

        r_inv = client.post(
            "/api/v1/org/members",
            json={"email": "new@org1.bd", "role": "AGENT"},
        )
        assert r_inv.status_code == (201 if can_invite else 403)

        r_audit = client.get("/api/v1/org/audit-logs")
        assert r_audit.status_code == (200 if can_audit else 403)


def test_tenant_isolation_org_a_cannot_read_or_mutate_org_b():
    store = InMemoryRBACStore()
    ctx_org1 = AuthContext(
        user=store.users[10],
        organization_id=1,
        role=Role.ORG_ADMIN,
        is_superadmin=False,
        ip_address="10.0.0.1",
    )
    client = TestClient(_make_app(ctx_org1))

    with patch("api.routes.org_admin.db_client", store):
        # Org 1 only sees Org 1 members (id 101), never Org 2 member (id 201)
        res = client.get("/api/v1/org/members")
        assert res.status_code == 200
        ids = [m["id"] for m in res.json()]
        assert ids == [101]

        # Org 1 attempting to mutate Org 2's member (201) gets 404
        res_patch = client.patch("/api/v1/org/members/201", json={"role": "AGENT"})
        assert res_patch.status_code == 404

        # Org 1 cannot escalate anyone to SUPER_ADMIN
        res_esc = client.patch("/api/v1/org/members/101", json={"role": "SUPER_ADMIN"})
        assert res_esc.status_code == 403


def test_audit_log_written_on_role_change_and_onboarding():
    store = InMemoryRBACStore()
    ctx = AuthContext(
        user=store.users[10],
        organization_id=1,
        role=Role.ORG_ADMIN,
        is_superadmin=False,
        ip_address="10.0.0.2",
    )
    client = TestClient(_make_app(ctx))

    with patch("api.routes.org_admin.db_client", store):
        r_onb = client.patch(
            "/api/v1/org/onboarding",
            json={"name": "Meghna Bank PLC", "timezone": "Asia/Dhaka", "default_language": "bn-BD"},
        )
        assert r_onb.status_code == 200
        assert r_onb.json()["onboarding_completed"] is True

        r_role = client.patch("/api/v1/org/members/101", json={"role": "SUPERVISOR"})
        assert r_role.status_code == 200

        logs = client.get("/api/v1/org/audit-logs").json()
        actions = [entry["action"] for entry in logs]
        assert "org.onboarding_updated" in actions
        assert "role.changed" in actions
        assert all(entry["organization_id"] == 1 for entry in logs)
