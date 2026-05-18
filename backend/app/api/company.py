"""
Sirket odakli API endpoint'leri.
"""

from datetime import date
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context

router = APIRouter()


async def get_workspace_id(user_id: str, db: AsyncSession) -> str:
    result = await db.execute(
        text("SELECT id FROM workspaces WHERE user_id = :uid LIMIT 1"),
        {"uid": user_id},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Calisma alani bulunamadi.")
    return str(row[0])


async def get_table_id(workspace_id: str, table_name: str, db: AsyncSession) -> str:
    result = await db.execute(
        text("SELECT id FROM user_tables WHERE workspace_id = :ws_id AND name = :name LIMIT 1"),
        {"ws_id": workspace_id, "name": table_name},
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tablo bulunamadi.")
    return str(row[0])


def get_risk_level(avg_overdue: float, overdue_total: float) -> str:
    if avg_overdue > 15 or overdue_total > 50000:
        return "yuksek"
    if avg_overdue > 7:
        return "orta"
    return "dusuk"


@router.get("/faturalar/gecikme-analizi")
async def invoice_delay_analysis(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    await set_rls_context(user_id, db)
    workspace_id = await get_workspace_id(user_id, db)
    table_id = await get_table_id(workspace_id, "faturalar", db)

    result = await db.execute(
        text(
            """
            SELECT data->>'musteri_adi', data->>'fatura_no', data->>'durum', data->>'vade_tarihi', data->>'tutar'
            FROM user_rows
            WHERE table_id = :tid AND is_deleted = FALSE
            ORDER BY (data->>'vade_tarihi')::date ASC NULLS LAST
            """
        ),
        {"tid": table_id},
    )

    grouped: Dict[str, Dict[str, Any]] = {}
    today = date.today()
    for row in result.fetchall():
        customer = row[0] or "Bilinmeyen Musteri"
        invoice_no = row[1] or "-"
        status_value = row[2] or "Bekliyor"
        due = row[3]
        amount = float(row[4] or 0)

        overdue_days = 0
        if due and status_value != "Odendi":
            try:
                overdue_days = max(0, (today - date.fromisoformat(due)).days)
            except ValueError:
                overdue_days = 0

        current = grouped.setdefault(
            customer,
            {
                "musteri": customer,
                "fatura_sayisi": 0,
                "gecikmis_fatura_sayisi": 0,
                "toplam_tutar": 0.0,
                "gecikmis_tutar": 0.0,
                "ortalama_gecikme_gunu": 0.0,
                "risk": "dusuk",
                "faturalar": [],
            },
        )
        current["fatura_sayisi"] += 1
        current["toplam_tutar"] += amount
        if overdue_days > 0 or status_value == "Gecikmis":
            current["gecikmis_fatura_sayisi"] += 1
            current["gecikmis_tutar"] += amount

        current["faturalar"].append(
            {
                "fatura_no": invoice_no,
                "durum": status_value,
                "vade_tarihi": due,
                "tutar": amount,
                "gecikme_gunu": overdue_days,
            }
        )

    analysis: List[Dict[str, Any]] = []
    for customer_data in grouped.values():
        delays = [invoice["gecikme_gunu"] for invoice in customer_data["faturalar"] if invoice["gecikme_gunu"] > 0]
        avg_delay = round(sum(delays) / len(delays), 1) if delays else 0.0
        customer_data["ortalama_gecikme_gunu"] = avg_delay
        customer_data["risk"] = get_risk_level(avg_delay, customer_data["gecikmis_tutar"])
        customer_data["toplam_tutar"] = round(customer_data["toplam_tutar"], 2)
        customer_data["gecikmis_tutar"] = round(customer_data["gecikmis_tutar"], 2)
        analysis.append(customer_data)

    analysis.sort(key=lambda item: (item["risk"], item["gecikmis_tutar"]), reverse=True)
    return {"analiz": analysis}
