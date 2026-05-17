from fastapi import Depends, HTTPException, status, Request, Cookie
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.core.database import get_db
from app.security.auth import verify_token


async def get_current_user_id(
    request: Request,
    access_token: Optional[str] = Cookie(default=None),
) -> str:
    """
    HTTP-Only cookie'den JWT okur, doğrular ve user_id döner.
    Korumalı endpoint'lerde dependency olarak kullanılır.
    """
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Oturum bulunamadı. Lütfen giriş yapın.",
        )
    payload = verify_token(access_token)
    return payload["sub"]


async def set_rls_context(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AsyncSession:
    """
    PostgreSQL RLS context'ini ayarlar.
    Her protected endpoint'te bu dependency çalışır.
    Tüm DB sorguları otomatik user_id ile filtrelenir.
    """
    await db.execute(
        "SELECT set_user_context(:user_id)",
        {"user_id": user_id},
    )
    return db
