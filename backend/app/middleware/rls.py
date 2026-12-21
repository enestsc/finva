from fastapi import HTTPException, status, Request, Cookie
from typing import Optional
from app.core.database import set_rls_context  # noqa: F401 (tek giris noktasi)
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
