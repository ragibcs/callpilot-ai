"""Tenant-scoped repository for Bangladesh IPTSP SIP Trunks and E.164 DIDs."""

from typing import Optional

from sqlalchemy import select

from api.db.base_client import BaseDBClient
from api.db.models import IPTSPTrunkModel, TenantDIDModel
from api.utils.crypto import encrypt_secret
from api.utils.phone import normalize_phone_e164


class TelephonyBDClient(BaseDBClient):
    async def list_iptsp_trunks(self, organization_id: int) -> list[IPTSPTrunkModel]:
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(IPTSPTrunkModel)
                .where(IPTSPTrunkModel.organization_id == organization_id)
                .order_by(IPTSPTrunkModel.created_at.desc())
            )
            return list(result.scalars().all())

    async def create_iptsp_trunk(
        self,
        organization_id: int,
        *,
        name: str,
        provider_name: str,
        sip_host: str,
        sip_port: int = 5060,
        transport: str = "udp",
        auth_username: Optional[str] = None,
        password: Optional[str] = None,
        outbound_clid: Optional[str] = None,
        max_channels: int = 10,
    ) -> IPTSPTrunkModel:
        clid_e164 = normalize_phone_e164(outbound_clid) if outbound_clid else None
        encrypted_pw = encrypt_secret(password) if password else None
        async with self.tenant_session(organization_id) as session:
            trunk = IPTSPTrunkModel(
                organization_id=organization_id,
                name=name,
                provider_name=provider_name,
                sip_host=sip_host,
                sip_port=sip_port,
                transport=transport,
                auth_username=auth_username,
                encrypted_password=encrypted_pw,
                outbound_clid_e164=clid_e164,
                max_channels=max_channels,
                registration_status="REGISTERED" if sip_host else "UNREGISTERED",
            )
            session.add(trunk)
            await session.flush()
            await session.refresh(trunk)
            return trunk

    async def list_tenant_dids(self, organization_id: int) -> list[TenantDIDModel]:
        async with self.tenant_session(organization_id) as session:
            result = await session.execute(
                select(TenantDIDModel)
                .where(TenantDIDModel.organization_id == organization_id)
                .order_by(TenantDIDModel.created_at.desc())
            )
            return list(result.scalars().all())

    async def create_tenant_did(
        self,
        organization_id: int,
        *,
        raw_phone: str,
        trunk_id: Optional[int] = None,
        route_type: str = "AI_AGENT",
        route_target_id: Optional[str] = None,
        default_language: str = "bn-BD",
        recording_enabled: bool = True,
        disclosure_text: Optional[str] = None,
    ) -> TenantDIDModel:
        phone_e164 = normalize_phone_e164(raw_phone)
        async with self.tenant_session(organization_id) as session:
            did = TenantDIDModel(
                organization_id=organization_id,
                trunk_id=trunk_id,
                phone_e164=phone_e164,
                route_type=route_type,
                route_target_id=route_target_id,
                default_language=default_language,
                recording_enabled=recording_enabled,
                disclosure_text=disclosure_text,
            )
            session.add(did)
            await session.flush()
            await session.refresh(did)
            return did
