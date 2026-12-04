"""Secure allowlisted .env configuration manager (SUPER_ADMIN only, masked reads, atomic writes)."""

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EnvFieldSpec:
    key: str
    group: str
    label: str
    secret: bool = True
    description: str = ""


# Strict allowlist: never allow HTTP mutation of DATABASE_URL, OSS_JWT_SECRET, PYTHONPATH, etc.
ALLOWED_ENV_FIELDS: tuple[EnvFieldSpec, ...] = (
    # Voice AI Providers (Bangla / English / Banglish)
    EnvFieldSpec("DEEPGRAM_API_KEY", "Voice AI Providers", "Deepgram API Key (Nova-3 bn)", True),
    EnvFieldSpec("AZURE_SPEECH_KEY", "Voice AI Providers", "Azure Speech Key (bn-BD)", True),
    EnvFieldSpec("AZURE_SPEECH_REGION", "Voice AI Providers", "Azure Speech Region", False, "e.g., southeastasia"),
    EnvFieldSpec("GOOGLE_API_KEY", "Voice AI Providers", "Google Gemini Live / Chirp API Key", True),
    EnvFieldSpec("OPENAI_API_KEY", "Voice AI Providers", "OpenAI API Key", True),
    EnvFieldSpec("ANTHROPIC_API_KEY", "Voice AI Providers", "Anthropic API Key", True),
    EnvFieldSpec("ELEVENLABS_API_KEY", "Voice AI Providers", "ElevenLabs v3 API Key (Optional)", True),
    # Telephony Edge (FreeSWITCH + Coturn)
    EnvFieldSpec("FREESWITCH_ESL_HOST", "Telephony Edge", "FreeSWITCH ESL Host", False, "e.g., freeswitch"),
    EnvFieldSpec("FREESWITCH_ESL_PORT", "Telephony Edge", "FreeSWITCH ESL Port", False, "default 8021"),
    EnvFieldSpec("FREESWITCH_ESL_PASSWORD", "Telephony Edge", "FreeSWITCH ESL Password", True),
    EnvFieldSpec("FREESWITCH_SIP_WSS_URL", "Telephony Edge", "FreeSWITCH SIP WSS URL", False, "e.g., wss://sip.example.com:7443"),
    EnvFieldSpec("ENABLE_COTURN", "Telephony Edge", "Enable Coturn TURN Relay", False, "true or false"),
    EnvFieldSpec("TURN_HOST", "Telephony Edge", "Coturn TURN Host", False),
    EnvFieldSpec("TURN_SECRET", "Telephony Edge", "Coturn TURN Shared Secret", True),
    # Bangladesh Local Billing
    EnvFieldSpec("SSLCOMMERZ_STORE_ID", "Bangladesh Billing", "SSLCommerz Store ID", False),
    EnvFieldSpec("SSLCOMMERZ_STORE_PASSWD", "Bangladesh Billing", "SSLCommerz Store Password", True),
    EnvFieldSpec("SSLCOMMERZ_SANDBOX", "Bangladesh Billing", "SSLCommerz Sandbox Mode", False, "true or false"),
    EnvFieldSpec("BKASH_APP_KEY", "Bangladesh Billing", "bKash App Key", True),
    EnvFieldSpec("BKASH_APP_SECRET", "Bangladesh Billing", "bKash App Secret", True),
    EnvFieldSpec("BKASH_USERNAME", "Bangladesh Billing", "bKash Merchant Username", False),
    EnvFieldSpec("BKASH_PASSWORD", "Bangladesh Billing", "bKash Merchant Password", True),
    EnvFieldSpec("BKASH_SANDBOX", "Bangladesh Billing", "bKash Sandbox Mode", False, "true or false"),
    # General / Storage
    EnvFieldSpec("PUBLIC_BASE_URL", "General & Storage", "Public Base URL", False),
    EnvFieldSpec("ENABLE_CALL_RECORDING_UPLOAD", "General & Storage", "Enable Recording Upload to MinIO/S3", False, "true or false"),
    EnvFieldSpec("ENABLE_SIGNUP", "General & Storage", "Allow Public Registration", False, "true or false"),
)

ALLOWED_ENV_MAP: dict[str, EnvFieldSpec] = {f.key: f for f in ALLOWED_ENV_FIELDS}


def default_env_file_path() -> Path:
    custom = os.getenv("CALLPILOT_ENV_FILE")
    if custom:
        return Path(custom)
    return Path(__file__).resolve().parents[3] / "api" / ".env"


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def read_masked_env_settings(env_path: Path | None = None) -> list[dict[str, object]]:
    """Return allowlisted env fields; secrets are NEVER returned in plaintext."""
    path = env_path or default_env_file_path()
    file_vals = _parse_env_file(path)
    items: list[dict[str, object]] = []
    for spec in ALLOWED_ENV_FIELDS:
        val = file_vals.get(spec.key)
        if val is None or val == "":
            val = os.getenv(spec.key, "")
        is_set = bool(val)
        items.append(
            {
                "key": spec.key,
                "group": spec.group,
                "label": spec.label,
                "secret": spec.secret,
                "description": spec.description,
                "is_set": is_set,
                "value": ("••••••••" if is_set else "") if spec.secret else val,
            }
        )
    return items


def _sanitize_value(key: str, value: str) -> str:
    if "\n" in value or "\r" in value or "\x00" in value:
        raise ValueError(f"Invalid control character in value for {key}")
    return value.strip()


def update_env_settings(
    updates: dict[str, str | None],
    *,
    env_path: Path | None = None,
) -> list[str]:
    """Atomically update allowlisted keys in .env and sync os.environ; returns updated key names."""
    unknown = [k for k in updates if k not in ALLOWED_ENV_MAP]
    if unknown:
        raise ValueError(f"Disallowed environment key(s): {', '.join(sorted(unknown))}")

    sanitized: dict[str, str | None] = {}
    for k, v in updates.items():
        if v is None:
            sanitized[k] = None
        else:
            sanitized[k] = _sanitize_value(k, v)

    path = env_path or default_env_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    existing_lines = (
        path.read_text(encoding="utf-8", errors="replace").splitlines()
        if path.exists()
        else []
    )
    remaining = dict(sanitized)
    new_lines: list[str] = []

    for line in existing_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            new_lines.append(line)
            continue
        k = stripped.split("=", 1)[0].strip()
        if k in remaining:
            new_val = remaining.pop(k)
            if new_val is not None:
                new_lines.append(f"{k}={new_val}")
            # If new_val is None, omit line to unset key
        else:
            new_lines.append(line)

    for k, new_val in remaining.items():
        if new_val is not None:
            new_lines.append(f"{k}={new_val}")

    # Atomic write via temp file in the same directory
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=str(path.parent), delete=False
    ) as tmp:
        tmp.write("\n".join(new_lines) + ("\n" if new_lines else ""))
        tmp_path = Path(tmp.name)
    os.replace(tmp_path, path)
    os.chmod(path, 0o600)

    # Sync live process environment
    for k, new_val in sanitized.items():
        if new_val is None or new_val == "":
            os.environ.pop(k, None)
        else:
            os.environ[k] = new_val

    return sorted(sanitized.keys())
