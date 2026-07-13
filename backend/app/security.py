"""Small stateless auth helper for the API and frontend demo.

This intentionally uses only the Python standard library so the backend does
not gain another runtime dependency. Tokens are HMAC-signed JSON payloads.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.settings import get_settings

_bearer = HTTPBearer(auto_error=False)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _sign(payload: str, secret: str) -> str:
    return _b64(hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest())


def verify_password(password: str) -> bool:
    settings = get_settings()
    expected = settings.admin_password
    return hmac.compare_digest(password, expected)


def create_access_token(*, subject: str, role: str = "admin") -> str:
    settings = get_settings()
    now = int(time.time())
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + settings.auth_token_ttl_minutes * 60,
    }
    encoded = _b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{encoded}.{_sign(encoded, settings.auth_secret)}"


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload, signature = token.split(".", 1)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token")
    expected = _sign(payload, settings.auth_secret)
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token signature")
    data = json.loads(_unb64(payload))
    if int(data.get("exp") or 0) < int(time.time()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token expired")
    return data


async def require_auth(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict[str, Any]:
    settings = get_settings()
    if not settings.auth_enabled:
        return {"sub": "dev", "role": "admin"}
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    return decode_access_token(credentials.credentials)
