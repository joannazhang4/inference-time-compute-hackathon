"""
Column-level encryption for sensitive patient fields stored in PostgreSQL.

Uses Fernet symmetric encryption (AES-128-CBC + HMAC-SHA256).
Set ENCRYPTION_KEY in .env — generate with:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
"""

import os
import json
import base64

from cryptography.fernet import Fernet, InvalidToken

_KEY_ENV = os.getenv("ENCRYPTION_KEY", "")

# If no key is configured, use a no-op cipher so the app still runs in dev.
# Log a warning so developers know encryption is disabled.
if not _KEY_ENV:
    import logging
    logging.getLogger(__name__).warning(
        "ENCRYPTION_KEY not set — patient PHI fields will be stored in plaintext. "
        "Set ENCRYPTION_KEY in .env for production."
    )
    _fernet = None
else:
    _fernet = Fernet(_KEY_ENV.encode() if isinstance(_KEY_ENV, str) else _KEY_ENV)


# ── primitives ───────────────────────────────────────────────────────────────

def encrypt(value: str) -> str:
    """Encrypt a string; returns a URL-safe base64 token."""
    if _fernet is None or not value:
        return value
    return _fernet.encrypt(value.encode()).decode()


def decrypt(token: str) -> str:
    """Decrypt a token produced by encrypt(); returns plaintext."""
    if _fernet is None or not token:
        return token
    try:
        return _fernet.decrypt(token.encode()).decode()
    except (InvalidToken, Exception):
        return token  # already plaintext (migration path) or corrupted — surface as-is


def encrypt_json(obj) -> str:
    """Serialize obj to JSON then encrypt. Returns encrypted string."""
    if _fernet is None or obj is None:
        return json.dumps(obj) if obj is not None else None
    return encrypt(json.dumps(obj))


def decrypt_json(token: str):
    """Decrypt an encrypt_json token back to a Python object."""
    if _fernet is None or not token:
        return json.loads(token) if token else None
    try:
        plaintext = decrypt(token)
        return json.loads(plaintext)
    except Exception:
        return None


# ── Patient field helpers ─────────────────────────────────────────────────────

# Fields on the Patient model that should be encrypted at rest.
PHI_TEXT_FIELDS = [
    "first_name", "last_name", "date_of_birth", "phone",
    "raw_pdf_text",
]


def encrypt_patient_fields(data: dict) -> dict:
    """Return a copy of data with PHI text fields encrypted."""
    out = dict(data)
    for field in PHI_TEXT_FIELDS:
        if field in out and out[field] is not None:
            out[field] = encrypt(str(out[field]))
    if "raw_sections" in out and out["raw_sections"] is not None:
        out["raw_sections"] = encrypt_json(out["raw_sections"])
    return out


def decrypt_patient_fields(data: dict) -> dict:
    """Return a copy of data with PHI text fields decrypted."""
    out = dict(data)
    for field in PHI_TEXT_FIELDS:
        if field in out and out[field] is not None:
            out[field] = decrypt(str(out[field]))
    if "raw_sections" in out and isinstance(out["raw_sections"], str):
        out["raw_sections"] = decrypt_json(out["raw_sections"])
    return out
