"""
Notification API endpoints.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context

router = APIRouter()


@router.get("")
async def list_notifications(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    await set_rls_context(user_id, db)
    result = await db.execute(
        text(
            """
            SELECT id, type, title, body, priority, is_read, action_url, metadata, created_at, read_at
            FROM notifications
            WHERE user_id = :uid
            ORDER BY created_at DESC
            LIMIT 20
            """
        ),
        {"uid": user_id},
    )
    rows = result.fetchall()
    return {
        "notifications": [
            {
                "id": str(row[0]),
                "type": row[1],
                "title": row[2],
                "body": row[3],
                "priority": row[4],
                "is_read": row[5],
                "action_url": row[6],
                "metadata": row[7] if isinstance(row[7], dict) else {},
                "created_at": row[8].isoformat() if row[8] else "",
                "read_at": row[9].isoformat() if row[9] else None,
            }
            for row in rows
        ]
    }


@router.patch("/{notification_id}/read")
async def mark_notification_as_read(
    notification_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, str]:
    await set_rls_context(user_id, db)
    result = await db.execute(
        text(
            """
            UPDATE notifications
            SET is_read = TRUE, read_at = NOW()
            WHERE id = :nid AND user_id = :uid
            """
        ),
        {"nid": notification_id, "uid": user_id},
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bildirim bulunamadi.")
    await db.commit()
    return {"message": "Bildirim okundu olarak isaretlendi."}


@router.patch("/read-all")
async def mark_all_notifications_as_read(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, str]:
    await set_rls_context(user_id, db)
    await db.execute(
        text(
            """
            UPDATE notifications
            SET is_read = TRUE, read_at = NOW()
            WHERE user_id = :uid AND is_read = FALSE
            """
        ),
        {"uid": user_id},
    )
    await db.commit()
    return {"message": "Tum bildirimler okundu olarak isaretlendi."}
