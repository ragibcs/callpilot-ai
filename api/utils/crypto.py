"""AES-256-GCM encryption helper for SIP trunks and provider credentials at rest."""

import base64
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from api.constants import CREDENTIAL_ENCRYPTION_KEY


def _derive_key(secret: str | None = None) -> bytes:
    raw = secret if secret is not None else CREDENTIAL_ENCRYPTION_KEY
    if not raw:
        raise RuntimeError("CREDENTIAL_ENCRYPTION_KEY must be configured")
    return hashlib.sha256(raw.encode("utf-8")).digest()


def encrypt_secret(plaintext: str, *, key_material: str | None = None) -> str:
    """Encrypt a UTF-8 secret with AES-256-GCM and return base64(nonce + ciphertext)."""
    aesgcm = AESGCM(_derive_key(key_material))
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt_secret(token: str, *, key_material: str | None = None) -> str:
    """Decrypt a base64(nonce + ciphertext) token produced by encrypt_secret."""
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    nonce, ciphertext = raw[:12], raw[12:]
    aesgcm = AESGCM(_derive_key(key_material))
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")
