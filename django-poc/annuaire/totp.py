"""TOTP (RFC 6238) sans dépendance supplémentaire."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time


def nouveau_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _cle(secret: str) -> bytes:
    padding = "=" * ((8 - len(secret) % 8) % 8)
    return base64.b32decode(secret.upper() + padding, casefold=True)


def code_totp(secret: str, instant: int | None = None, pas: int = 30) -> str:
    compteur = int((instant if instant is not None else time.time()) // pas)
    digest = hmac.new(_cle(secret), struct.pack(">Q", compteur), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    nombre = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{nombre % 1_000_000:06d}"


def code_valide(secret: str, code: str, fenetre: int = 1) -> bool:
    saisi = "".join(c for c in (code or "") if c.isdigit())
    if len(saisi) != 6:
        return False
    maintenant = int(time.time())
    for delta in range(-fenetre, fenetre + 1):
        if hmac.compare_digest(code_totp(secret, maintenant + delta * 30), saisi):
            return True
    return False


def uri_otpauth(secret: str, compte: str) -> str:
    return f"otpauth://totp/Annuaire%20TSA:{compte}?secret={secret}&issuer=Annuaire%20TSA&digits=6&period=30"
