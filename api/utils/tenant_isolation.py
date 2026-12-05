"""Tenant namespace & path-traversal isolation helpers for Redis keys, MinIO/S3 keys, and FreeSWITCH contexts."""

from __future__ import annotations

import re

_SAFE_SEGMENT_RE = re.compile(r"^[a-zA-Z0-9._-]+$")


def tenant_redis_key(organization_id: int, *parts: str) -> str:
    """Build a strictly tenant-scoped Redis key (`callpilot:org:{org_id}:...`)."""
    if not isinstance(organization_id, int) or organization_id <= 0:
        raise ValueError("organization_id must be a positive integer")
    if not parts:
        raise ValueError("At least one Redis key segment is required")
    cleaned: list[str] = []
    for part in parts:
        seg = part.strip()
        if not seg or ":" in seg or " " in seg or ".." in seg:
            raise ValueError(f"Unsafe Redis key segment: {part!r}")
        cleaned.append(seg)
    return f"callpilot:org:{organization_id}:" + ":".join(cleaned)


def tenant_s3_key(organization_id: int, *parts: str) -> str:
    """Build a strictly tenant-scoped MinIO/S3 object key (`{org_id}/...`) rejecting traversal."""
    if not isinstance(organization_id, int) or organization_id <= 0:
        raise ValueError("organization_id must be a positive integer")
    if not parts:
        raise ValueError("At least one S3 key segment is required")
    cleaned: list[str] = []
    for part in parts:
        for seg in part.strip("/").split("/"):
            if not seg or seg in {".", ".."} or not _SAFE_SEGMENT_RE.match(seg):
                raise ValueError(f"Unsafe S3 object key segment: {part!r}")
            cleaned.append(seg)
    return f"{organization_id}/" + "/".join(cleaned)


def assert_tenant_s3_key(organization_id: int, s3_key: str) -> str:
    """Verify an S3 key belongs strictly to `organization_id` and contains no path traversal."""
    expected_prefix = f"{organization_id}/"
    if not s3_key.startswith(expected_prefix) or ".." in s3_key:
        raise ValueError(
            f"Cross-tenant or unsafe S3 key {s3_key!r} for organization {organization_id}"
        )
    return s3_key


def tenant_freeswitch_context(organization_id: int) -> str:
    """Return isolated FreeSWITCH dialplan context for a tenant."""
    if not isinstance(organization_id, int) or organization_id <= 0:
        raise ValueError("organization_id must be a positive integer")
    return f"callpilot_org_{organization_id}"
