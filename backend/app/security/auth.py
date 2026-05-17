"""
JWT RS256 Token Yönetimi
-----------------------
- create_access_token: 15 dakikalık access token
- create_refresh_token: 7 günlük refresh token (JTI ile revoke edilebilir)
- verify_token: token doğrulama ve payload döndürme
"""

from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from typing import Optional
from fastapi import HTTPException, status

from app.core.config import settings

ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7


def _get_private_key() -> str:
    key = settings.JWT_SECRET_KEY
    if not key:
        # Development fallback — PRODUCTION'DA KULLANMA
        raise ValueError("JWT_SECRET_KEY ayarlanmamış!")
    # Satır sonları düzelt (env değişkenlerinden gelen \\n)
    return key.replace("\\n", "\n")


def _get_public_key() -> str:
    key = settings.JWT_PUBLIC_KEY
    if not key:
        raise ValueError("JWT_PUBLIC_KEY ayarlanmamış!")
    return key.replace("\\n", "\n")


def create_access_token(
    user_id: str,
    email: str,
    workspace_id: Optional[str] = None,
    category: Optional[str] = None,
    active_modules: Optional[list] = None,
) -> str:
    """
    RS256 imzalı access token oluşturur.
    Payload: sub (user_id), email, workspace_id, category, active_modules, exp, iat, type
    """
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


def create_refresh_token(user_id: str) -> str:
    """
    RS256 imzalı refresh token oluşturur.
    JTI (JWT ID) içerir — Redis'te revoke edilebilir.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        "iat": now,
        "type": "refresh",
        "jti": str(uuid4()),  # Benzersiz ID — revokasyon için
    }
    return jwt.encode(payload, _get_private_key(), algorithm=ALGORITHM)


def verify_token(token: str, expected_type: str = "access") -> dict:
    """
    Token'ı doğrular ve payload döner.
    Geçersiz veya süresi dolmuş token → 401 HTTP hatası.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Geçersiz veya süresi dolmuş oturum. Lütfen tekrar giriş yapın.",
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
