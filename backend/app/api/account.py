"""Hesap sahibinin kendi verisi: sifre degistirme, disa aktarma, silme."""

from __future__ import annotations

import json
from datetime import date
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.agent import forget_user
from app.api.auth import set_auth_cookies
from app.core.database import get_db, set_rls_context
from app.middleware.rls import get_current_user_id
from app.models.user import User
from app.security.auth import create_access_token, create_refresh_token
from app.security.password import hash_password, validate_password_strength, verify_password

router = APIRouter()

# Sira onemli: ilk ucu users/workspaces'e CASCADE'siz baglidir.
USER_TABLES = ("approval_requests", "agent_logs", "notifications")


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=1, max_length=200)


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=1, max_length=200)
    confirm: bool


async def current_user(user_id: str, db: AsyncSession) -> User:
    await set_rls_context(user_id, db)
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı bulunamadı.")
    return user


def require_password(user: User, password: str) -> None:
    # 400: oturum gecerli, yalnizca girilen sifre yanlis (401 istemcide oturumu kapatir).
    if not user.hashed_password or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mevcut şifre hatalı.")


@router.post("/password")
async def change_password(
    req: PasswordChangeRequest,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, str]:
    user = await current_user(user_id, db)
    require_password(user, req.current_password)
    errors = validate_password_strength(req.new_password)
    if errors:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=" ".join(errors))

    user.hashed_password = hash_password(req.new_password)
    user.token_version += 1
    await db.flush()
    # Bu cihaz oturumda kalir; digerleri yenileyemez.
    set_auth_cookies(
        response,
        create_access_token(user_id=str(user.id), email=user.email),
        create_refresh_token(user_id=str(user.id), version=user.token_version),
    )
    return {"message": "Şifre değiştirildi. Diğer cihazlardaki oturumlar kapatılacak."}


async def fetch_all(db: AsyncSession, query: str, user_id: str) -> list[Dict[str, Any]]:
    result = await db.execute(text(query), {"uid": user_id})
    return [dict(row._mapping) for row in result.fetchall()]


@router.get("/export")
async def export_data(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Response:
    user = await current_user(user_id, db)
    queries = {
        "calisma_alanlari": "SELECT id, name, category, active_modules, company_name, settings, created_at FROM workspaces WHERE user_id = :uid",
        "tablolar": "SELECT id, workspace_id, name, display_name FROM user_tables WHERE user_id = :uid",
        "kolonlar": "SELECT table_id, name, display_name, data_type, position FROM user_columns WHERE user_id = :uid ORDER BY table_id, position",
        "kayitlar": "SELECT table_id, data, created_at, updated_at FROM user_rows WHERE user_id = :uid AND is_deleted = FALSE ORDER BY table_id, created_at",
        "bildirimler": "SELECT title, body, created_at, is_read FROM notifications WHERE user_id = :uid",
        "sohbet_kayitlari": "SELECT role, content, created_at FROM agent_logs WHERE user_id = :uid",
        "onay_istekleri": "SELECT action, change_data, explanation, status, created_at FROM approval_requests WHERE user_id = :uid",
    }
    payload: Dict[str, Any] = {
        "hesap": {"email": user.email, "ad_soyad": user.full_name, "olusturulma": user.created_at},
    }
    for name, query in queries.items():
        payload[name] = await fetch_all(db, query, user_id)
    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="finva-verilerim-{date.today()}.json"'},
    )


@router.post("/delete-account")
async def delete_account(
    req: DeleteAccountRequest,
    response: Response,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, str]:
    user = await current_user(user_id, db)
    require_password(user, req.password)
    if not req.confirm:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Silme onaylanmadı.")

    for table in (*USER_TABLES, "workspaces"):  # workspaces: tablolar ve satirlar CASCADE
        await db.execute(text(f"DELETE FROM {table} WHERE user_id = :uid"), {"uid": user_id})
    await db.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": user_id})
    await db.commit()
    forget_user(user_id)
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/auth/refresh")
    return {"message": "Hesabın ve tüm verilerin silindi."}
