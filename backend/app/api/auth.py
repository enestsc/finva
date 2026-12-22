"""
Auth API Endpoint'leri
----------------------
POST /api/auth/register  → Yeni kullanıcı kaydı
POST /api/auth/login     → Giriş, HTTP-Only cookie set
POST /api/auth/logout    → Çıkış, cookie temizle
POST /api/auth/refresh   → Access token yenile
GET  /api/auth/me        → Mevcut kullanıcı bilgisi
"""

from fastapi import APIRouter, Depends, HTTPException, Response, Cookie, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.user import User
from app.models.workspace import Workspace
from app.security.auth import create_access_token, create_refresh_token, verify_token
from app.security.password import hash_password, verify_password, validate_password_strength
from app.schemas.auth import (
    RegisterRequest, LoginRequest, AuthResponse,
    UserResponse, WorkspaceResponse, MeResponse, RefreshResponse
)
from app.middleware.rls import get_current_user_id, set_rls_context
from app.core.config import settings

router = APIRouter()

# Cookie ayarları — cross-origin (Vercel → Railway) için production'da SameSite=None; Secure=True zorunlu
COOKIE_HTTPONLY = True
COOKIE_SECURE = settings.is_production
COOKIE_SAMESITE = "none" if settings.is_production else "lax"
# Cookie 7 gun yasar, icindeki JWT 15 dakikada biter: sayfa acilir, istemci
# 401 alinca /refresh ile yeniler.
ACCESS_COOKIE_MAX_AGE = 60 * 60 * 24 * 7
REFRESH_COOKIE_MAX_AGE = 60 * 60 * 24 * 7  # 7 gün


def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    """HTTP-Only cookie'leri set eder."""
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=COOKIE_HTTPONLY,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=ACCESS_COOKIE_MAX_AGE,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=COOKIE_HTTPONLY,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=REFRESH_COOKIE_MAX_AGE,
        path="/api/auth/refresh",  # Sadece refresh endpoint'inde gönderilir
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    req: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Yeni kullanıcı kaydı. Cookie set eder, onboarding'e yönlendir."""
    # 1. Email kontrolü
    existing = await db.execute(select(User).where(User.email == req.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu email adresi zaten kayıtlı.",
        )

    # 2. Şifre güç kontrolü
    errors = validate_password_strength(req.password)
    if errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Şifre gereksinimleri karşılanmıyor.", "errors": errors},
        )

    # 3. Kullanıcı oluştur
    user = User(
        email=req.email,
        full_name=req.full_name,
        hashed_password=hash_password(req.password),
    )
    db.add(user)
    await db.flush()  # id üret

    # 4. Token oluştur (workspace yok henüz — onboarding sonrası)
    access_token = create_access_token(
        user_id=str(user.id),
        email=user.email,
    )
    refresh_token = create_refresh_token(user_id=str(user.id), version=user.token_version or 0)

    set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        user=UserResponse.model_validate(user),
        workspace=None,
        message="Kayıt başarılı. Kuruluma yönlendiriliyorsun.",
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    req: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Email + şifre ile giriş. HTTP-Only cookie set eder."""
    # 1. Kullanıcı bul
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email veya şifre hatalı.",
        )

    # 2. Şifre doğrula
    if not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email veya şifre hatalı.",
        )

    # 3. last_login_at güncelle
    user.last_login_at = datetime.now(timezone.utc)

    # 4. Workspace bul
    await set_rls_context(str(user.id), db)
    ws_result = await db.execute(
        select(Workspace).where(Workspace.user_id == user.id)
    )
    workspace = ws_result.scalars().first()

    # 5. Token oluştur
    access_token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        workspace_id=str(workspace.id) if workspace else None,
        category=workspace.category if workspace else None,
        active_modules=workspace.active_modules if workspace else [],
    )
    refresh_token = create_refresh_token(user_id=str(user.id), version=user.token_version or 0)

    set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        user=UserResponse.model_validate(user),
        workspace=WorkspaceResponse.model_validate(workspace) if workspace else None,
        message="Giriş başarılı.",
    )


@router.post("/logout")
async def logout(response: Response):
    """Cookie'leri temizler."""
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/auth/refresh")
    return {"message": "Çıkış başarılı."}


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_token(
    response: Response,
    refresh_token: Optional[str] = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Refresh token ile yeni access token üretir."""
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token bulunamadı.",
        )

    payload = verify_token(refresh_token, expected_type="refresh")
    user_id = payload["sub"]

    # Kullanıcı ve workspace bilgilerini al
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı bulunamadı.")
    if payload.get("ver", 0) != user.token_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Oturum sona erdi.")

    await set_rls_context(str(user.id), db)
    ws_result = await db.execute(select(Workspace).where(Workspace.user_id == user.id))
    workspace = ws_result.scalars().first()

    new_access_token = create_access_token(
        user_id=str(user.id),
        email=user.email,
        workspace_id=str(workspace.id) if workspace else None,
        category=workspace.category if workspace else None,
        active_modules=workspace.active_modules if workspace else [],
    )

    response.set_cookie(
        key="access_token",
        value=new_access_token,
        httponly=COOKIE_HTTPONLY,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=ACCESS_COOKIE_MAX_AGE,
        path="/",
    )
    return RefreshResponse(message="Token yenilendi.")


@router.get("/ws-token")
async def get_ws_token(access_token: Optional[str] = Cookie(default=None)):
    """WebSocket bağlantısı için HTTP-only cookie'den token döner."""
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token bulunamadı.")
    # Suresi dolmus token 401 donmeli: istemci /refresh ile yenileyip tekrar ister.
    verify_token(access_token)
    return {"token": access_token}


@router.get("/me", response_model=MeResponse)
async def get_me(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Mevcut kullanıcı bilgilerini döner."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı.")

    await set_rls_context(user_id, db)
    ws_result = await db.execute(select(Workspace).where(Workspace.user_id == user.id))
    workspace = ws_result.scalars().first()

    return MeResponse(
        user=UserResponse.model_validate(user),
        workspace=WorkspaceResponse.model_validate(workspace) if workspace else None,
    )
