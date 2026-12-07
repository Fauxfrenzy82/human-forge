"""Authenticated encryption for HumanForge project artifacts at rest."""
import os
from cryptography.fernet import Fernet, InvalidToken

def encryption_enabled() -> bool:
    return bool(os.getenv("HUMANFORGE_ENCRYPTION_KEY"))

def _fernet():
    key=os.getenv("HUMANFORGE_ENCRYPTION_KEY")
    return Fernet(key.encode("ascii")) if key else None

def require_encryption_key(app_env: str):
    if app_env.lower()=="production" and not encryption_enabled():
        raise RuntimeError("HUMANFORGE_ENCRYPTION_KEY is required in production.")
    if encryption_enabled():
        _fernet()

def encrypt_bytes(data: bytes) -> bytes:
    cipher=_fernet()
    return cipher.encrypt(data) if cipher else data

def decrypt_bytes(data: bytes) -> bytes:
    cipher=_fernet()
    if cipher:
        try:
            return cipher.decrypt(data)
        except InvalidToken as exc:
            raise RuntimeError("Encrypted project artifact could not be authenticated; check the configured key.") from exc
    return data

def protect_text(value: str) -> str:
    if encryption_enabled():
        return "enc:v1:" + encrypt_bytes(value.encode("utf-8")).decode("ascii")
    return "plain:v1:" + value

def unprotect_text(value: str) -> str:
    if value.startswith("enc:v1:"):
        return decrypt_bytes(value[7:].encode("ascii")).decode("utf-8")
    if value.startswith("plain:v1:"):
        return value[9:]
    # Legacy unprefixed reports from pre-encryption prototypes.
    return value
