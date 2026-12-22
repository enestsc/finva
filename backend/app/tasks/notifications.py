"""
Phase 3 notification tasks.
"""

from __future__ import annotations

import asyncio
import json
from datetime import date
from typing import Any, Dict, List

from sqlalchemy import text

from app.core.database import AsyncSessionLocal, engine, set_rls_context
from app.tasks.celery_app import celery_app
from app.tools.finance_calc import due_reminders, local_today
from app.tools.portfolio_math import calculate_cashflow_projection, calculate_maas


def normalize_text(value: str) -> str:
    mapping = str.maketrans(
        {"ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u", "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u"}
    )
    return value.translate(mapping).lower().strip()


def try_amount(value: float) -> str:
    return f"₺{value:,.0f}".replace(",", ".")


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return normalize_text(value) in {"true", "1", "evet", "yes"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


async def get_table_rows(workspace_id: str, user_id: str, table_name: str) -> List[Dict[str, Any]]:
    async with AsyncSessionLocal() as db:
        await set_rls_context(user_id, db)
        result = await db.execute(
            text(
                """
                SELECT ur.data
                FROM user_rows ur
                JOIN user_tables ut ON ut.id = ur.table_id
                WHERE ut.workspace_id = :workspace_id
                  AND ut.user_id = :user_id
                  AND ut.name = :table_name
                  AND ur.is_deleted = FALSE
                ORDER BY ur.created_at ASC
                """
            ),
            {"workspace_id": workspace_id, "user_id": user_id, "table_name": table_name},
        )
        return [row[0] if isinstance(row[0], dict) else {} for row in result.fetchall()]


async def notification_exists(user_id: str, workspace_id: str, title: str) -> bool:
    async with AsyncSessionLocal() as db:
        await set_rls_context(user_id, db)
        result = await db.execute(
            text(
                """
                SELECT id
                FROM notifications
                WHERE user_id = :user_id
                  AND workspace_id = :workspace_id
                  AND title = :title
                  AND created_at::date = CURRENT_DATE
                LIMIT 1
                """
            ),
            {"user_id": user_id, "workspace_id": workspace_id, "title": title},
        )
        return result.fetchone() is not None


async def insert_notification(
    user_id: str,
    workspace_id: str,
    title: str,
    body: str,
    priority: str,
    metadata: Dict[str, Any],
) -> bool:
    if await notification_exists(user_id, workspace_id, title):
        return False
    async with AsyncSessionLocal() as db:
        await set_rls_context(user_id, db)
        await db.execute(
            text(
                """
                INSERT INTO notifications (user_id, workspace_id, type, title, body, priority, metadata)
                VALUES (:user_id, :workspace_id, 'rule', :title, :body, :priority, cast(:metadata as jsonb))
                """
            ),
            {
                "user_id": user_id,
                "workspace_id": workspace_id,
                "title": title,
                "body": body,
                "priority": priority,
                "metadata": json.dumps(metadata),
            },
        )
        await db.commit()
    return True


async def evaluate_workspace_rules(user_id: str, workspace_id: str, category: str) -> List[str]:
    created: List[str] = []
    if category != "sirket":
        cards = await get_table_rows(workspace_id, user_id, "kredi_kartlari")
        loans = await get_table_rows(workspace_id, user_id, "krediler")
        for item in due_reminders(cards, loans, local_today()):
            if await insert_notification(
                user_id, workspace_id, item["title"], item["body"], item["priority"], {"rule": "due_payment"}
            ):
                created.append(item["title"])
        return created

    invoices = await get_table_rows(workspace_id, user_id, "faturalar")
    expenses = await get_table_rows(workspace_id, user_id, "sabit_giderler")
    personnel = await get_table_rows(workspace_id, user_id, "personel")
    cash_rows = await get_table_rows(workspace_id, user_id, "nakit_akisi")

    overdue_total = 0.0
    today = date.today()
    receivables: List[Dict[str, Any]] = []
    for item in invoices:
        if normalize_text(str(item.get("durum", ""))) == "odendi":
            continue
        amount = float(item.get("tutar", 0) or 0)
        receivables.append(
            {"tutar": amount, "beklenen_tarih": item.get("vade_tarihi"), "aciklama": item.get("musteri_adi") or item.get("fatura_no") or "Tahsilat"}
        )
        try:
            overdue_days = max(0, (today - date.fromisoformat(str(item.get("vade_tarihi") or ""))).days)
        except ValueError:
            overdue_days = 0
        if overdue_days > 0 or normalize_text(str(item.get("durum", ""))) == "gecikmis":
            overdue_total += amount

    planned_payments: List[Dict[str, Any]] = []
    for item in expenses:
        if normalize_text(str(item.get("durum", ""))) != "aktif":
            continue
        day = min(max(int(item.get("odeme_gunu", 1) or 1), 1), 28)
        payment_date = date(today.year, today.month, day)
        if payment_date < today:
            payment_date = date(today.year + 1, 1, day) if today.month == 12 else date(today.year, today.month + 1, day)
        planned_payments.append(
            {"tutar": float(item.get("aylik_tutar", 0) or 0), "odeme_tarihi": payment_date.isoformat(), "aciklama": item.get("gider_adi") or "Sabit gider"}
        )

    salary_date = date(today.year, today.month, 1)
    if salary_date < today:
        salary_date = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)
    for item in personnel:
        if normalize_text(str(item.get("durum", ""))) in {"ayrildi", "ayrildi"}:
            continue
        salary = calculate_maas(float(item.get("brut_maas", 0) or 0))
        planned_payments.append(
            {"tutar": salary["toplam_isveren_maliyeti"], "odeme_tarihi": salary_date.isoformat(), "aciklama": f"Maas - {item.get('ad_soyad') or 'Calisan'}"}
        )

    current_cash = 0.0
    for item in cash_rows:
        if not parse_bool(item.get("gerceklesti")):
            continue
        amount = float(item.get("tutar", 0) or 0)
        current_cash += amount if normalize_text(str(item.get("tur", ""))) == "giris" else -amount

    projection = calculate_cashflow_projection(
        bekleyen_tahsilatlar=receivables,
        planlanan_odemeler=planned_payments,
        baslangic_kasasi=current_cash,
        gun_sayisi=30,
    )

    if overdue_total > 0:
        title = "Gecikmiş tahsilat riski"
        body = f"Gecikmiş fatura toplamı {try_amount(overdue_total)} oldu."
        inserted = await insert_notification(
            user_id,
            workspace_id,
            title,
            body,
            "high",
            {"rule": "overdue_invoices", "amount": overdue_total},
        )
        if inserted:
            created.append(title)

    if projection["nakit_acigi_var_mi"] and projection["min_bakiye"]:
        min_point = projection["min_bakiye"]
        title = "30 gün içinde nakit açığı riski"
        body = f"En düşük bakiye {date.fromisoformat(str(min_point['tarih'])):%d.%m.%Y} tarihinde {try_amount(min_point['kumulatif'])} görünüyor."
        inserted = await insert_notification(
            user_id,
            workspace_id,
            title,
            body,
            "high",
            {"rule": "cashflow_risk", "date": min_point["tarih"], "balance": min_point["kumulatif"]},
        )
        if inserted:
            created.append(title)

    return created


def run_in_new_loop(coroutine):
    """Her gorev yeni bir event loop acar; havuzdaki baglantilar o loop'la kapanmali."""

    async def _main():
        try:
            return await coroutine
        finally:
            await engine.dispose()

    return asyncio.run(_main())


@celery_app.task(name="finva.notifications.daily_check")
def daily_notification_check() -> dict:
    async def _run() -> dict:
        async with AsyncSessionLocal() as db:
            result = await db.execute(text("SELECT id, user_id, category FROM list_workspaces_for_jobs()"))
            workspaces = result.fetchall()
        created: List[str] = []
        for row in workspaces:
            created.extend(await evaluate_workspace_rules(str(row[1]), str(row[0]), str(row[2] or "")))
        return {"status": "ok", "created": created, "count": len(created)}

    return run_in_new_loop(_run())


@celery_app.task(name="finva.notifications.seed_demo")
def seed_demo_notification(user_id: str, workspace_id: str) -> dict:
    async def _write() -> None:
        await insert_notification(
            user_id=user_id,
            workspace_id=workspace_id,
            title="Phase 3 bildirimi hazir",
            body="Yeni ajan websocket akisi aktif edildi.",
            priority="normal",
            metadata={"seed": True},
        )

    run_in_new_loop(_write())
    return {"status": "ok"}
