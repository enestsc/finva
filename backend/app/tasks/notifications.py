"""
Phase 3 bildirim gorevleri.
"""

from sqlalchemy import text

from app.core.database import AsyncSessionLocal
from app.tasks.celery_app import celery_app


@celery_app.task(name="finva.notifications.daily_check")
def daily_notification_check() -> dict:
    """Ilk dilimde yerel gorev kaydi yapar; ilerleyen adimlarda kural motoru genisletilir."""
    return {"status": "ok", "message": "Daily notification check task registered."}


@celery_app.task(name="finva.notifications.seed_demo")
def seed_demo_notification(user_id: str, workspace_id: str) -> dict:
    async def _write() -> None:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT set_user_context(:user_id)"), {"user_id": user_id})
            await db.execute(
                text(
                    """
                    INSERT INTO notifications (user_id, workspace_id, type, title, body, priority)
                    VALUES (:user_id, :workspace_id, 'phase3', :title, :body, 'normal')
                    """
                ),
                {
                    "user_id": user_id,
                    "workspace_id": workspace_id,
                    "title": "Phase 3 bildirimi hazir",
                    "body": "Yeni ajan websocket akisi aktif edildi.",
                },
            )
            await db.commit()

    import asyncio

    asyncio.run(_write())
    return {"status": "ok"}
