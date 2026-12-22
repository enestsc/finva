"""
JWT RS256 token utilities.
"""

import base64
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import (
    load_der_private_key,
    load_der_public_key,
    load_pem_private_key,
)
from fastapi import HTTPException, status
from jose import JWTError, jwt

from app.core.config import settings

ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7


def _normalize_key(key: str, header: str, footer: str) -> str:
    normalized = key.strip().replace("\\n", "\n")
    if "BEGIN " in normalized:
        return normalized

    compact = "".join(normalized.split())
    padding = "=" * (-len(compact) % 4)
    der_bytes = base64.b64decode(compact + padding)

    if "PRIVATE" in header:
        key_obj = load_der_private_key(der_bytes, password=None)
        pem_bytes = key_obj.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    else:
        key_obj = load_der_public_key(der_bytes)
        pem_bytes = key_obj.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    return pem_bytes.decode("utf-8")


def _get_private_key() -> str:
    key = settings.JWT_SECRET_KEY
    if not key:
        raise ValueError("JWT_SECRET_KEY ayarlanmamis!")
    return _normalize_key(key, "-----BEGIN PRIVATE KEY-----", "-----END PRIVATE KEY-----")


def _get_public_key() -> str:
    key = settings.JWT_PUBLIC_KEY
    if not key:
        private = load_pem_private_key(_get_private_key().encode(), password=None)
        return private.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")
    return _normalize_key(key, "-----BEGIN PUBLIC KEY-----", "-----END PUBLIC KEY-----")


def create_access_token(
    user_id: str,
    email: str,
    workspace_id: Optional[str] = None,
    category: Optional[str] = None,
    active_modules: Optional[list] = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "workspace_id": workspace_id,
        "category": category,
        "active_modules": active_modules or [],
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, _get_private_key(), algorithm=ALGORITHM)


def create_refresh_token(user_id: str, version: int = 0) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        "iat": now,
        "type": "refresh",
        "ver": version,
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, _get_private_key(), algorithm=ALGORITHM)


def verify_token(token: str, expected_type: str = "access") -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Geçersiz veya süresi dolmuş oturum. Lütfen tekrar giriş yap.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, _get_public_key(), algorithms=[ALGORITHM])
        token_type = payload.get("type")
        if token_type != expected_type:
            raise credentials_exception
        return payload
    except JWTError:
        raise credentials_exception
