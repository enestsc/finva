"""
Kisisel finans ozeti.

GET /api/finance/summary?month=YYYY-MM
PUT /api/finance/budget
POST /api/finance/card-payment
GET /api/finance/export.csv

Kayit ekleme / duzenleme / silme genel tablo API'si uzerinden yapilir.
"""

import csv
import io
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.schema_cache import update_schema_cache
from app.api.onboarding import ensure_personal_tables
from app.core.database import get_db
from app.middleware.rls import get_current_user_id, set_rls_context
from app.services import ledger
from app.tools import finance_calc as calc

router = APIRouter()


class BudgetRequest(BaseModel):
    aylik_butce: float = Field(ge=0, le=1_000_000_000)


async def personal_workspace(user_id: str, db: AsyncSession) -> tuple[str, float]:
    result = await db.execute(
        text("SELECT id, category, settings FROM workspaces WHERE user_id = :uid LIMIT 1"),
        {"uid": user_id},
    )
    row = result.fetchone()
    if not row or row[1] != "bireysel":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bireysel calisma alani bulunamadi.",
        )
    return str(row[0]), calc.to_float((row[2] or {}).get("aylik_butce"))


async def rows_by_table(
    workspace_id: str, user_id: str, db: AsyncSession
) -> Dict[str, List[Dict[str, Any]]]:
    result = await db.execute(
        text(
            """
            SELECT t.name, r.id, r.data
            FROM user_rows r JOIN user_tables t ON t.id = r.table_id
            WHERE t.workspace_id = :ws AND r.user_id = :uid AND r.is_deleted = FALSE
            ORDER BY r.created_at DESC
            """
        ),
        {"ws": workspace_id, "uid": user_id},
    )
    tables: Dict[str, List[Dict[str, Any]]] = {}
    for name, row_id, data in result.fetchall():
        tables.setdefault(name, []).append({**data, "id": str(row_id)})
    return tables


@router.get("/summary")
async def summary(
    month: Optional[str] = Query(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    await set_rls_context(user_id, db)
    workspace_id, budget = await personal_workspace(user_id, db)
    if await ensure_personal_tables(workspace_id, user_id, db):
        await db.commit()
        await set_rls_context(user_id, db)
        await update_schema_cache(workspace_id, user_id, db)

    today = calc.local_today()
    year, month_no = (int(p) for p in month.split("-")) if month else (today.year, today.month)
    tables = await rows_by_table(workspace_id, user_id, db)
    movements = tables.get("gelir_gider", [])
    cards = tables.get("kredi_kartlari", [])
    loans = tables.get("krediler", [])
    subscriptions = tables.get("abonelikler", [])

    spending = calc.month_summary(movements, year, month_no, today, budget)
    in_month = [
        r for r in movements
        if r.get("tur") == "Gider" and str(r.get("tarih", "")).startswith(f"{year:04d}-{month_no:02d}")
    ]
    banks = calc.bank_totals(tables.get("banka_hesaplari", []))
    investments = sum(calc.to_float(r.get("guncel_deger")) for r in tables.get("portfoy", []))
    card_debt = sum(calc.to_float(r.get("guncel_borc")) for r in cards)
    loan_debt = sum(
        calc.to_float(r.get("kalan_bakiye")) for r in loans if r.get("durum") != "Ödendi"
    )

    return {
        "ay": f"{year:04d}-{month_no:02d}",
        "harcama": spending,
        "son_harcamalar": sorted(in_month, key=lambda r: str(r.get("tarih")), reverse=True),
        "abonelik_uyarisi": calc.unused_subscriptions(subscriptions, today),
        "banka": banks,
        "kartlar": [calc.card_status(card, today) for card in cards],
        "yaklasan": calc.upcoming_payments(cards, loans, subscriptions, today),
        "bekleyen_tekrarlar": calc.pending_recurring(movements, subscriptions, today),
        "varlik": {
            "banka": banks["toplam"],
            "yatirim": round(investments, 2),
            "kart_borcu": round(card_debt, 2),
            "kredi_borcu": round(loan_debt, 2),
            "net": round(banks["toplam"] + investments - card_debt - loan_debt, 2),
        },
    }


@router.put("/budget")
async def set_budget(
    req: BudgetRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, float]:
    await set_rls_context(user_id, db)
    workspace_id, _ = await personal_workspace(user_id, db)
    await db.execute(
        text(
            """
            UPDATE workspaces
            SET settings = COALESCE(settings, '{}'::jsonb)
                || jsonb_build_object('aylik_butce', CAST(:budget AS numeric))
            WHERE id = :ws AND user_id = :uid
            """
        ),
        {"budget": req.aylik_butce, "ws": workspace_id, "uid": user_id},
    )
    await db.commit()
    return {"aylik_butce": req.aylik_butce}


class CardPaymentRequest(BaseModel):
    card_id: uuid.UUID
    account_id: uuid.UUID
    tutar: float = Field(gt=0, le=1_000_000_000)


@router.post("/card-payment")
async def pay_card(
    req: CardPaymentRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, str]:
    """Hesaptan kart borcu odemesi: harcama sayilmaz, yalnizca bakiyeler degisir."""
    await set_rls_context(user_id, db)
    workspace_id, _ = await personal_workspace(user_id, db)
    tables = await rows_by_table(workspace_id, user_id, db)
    card_ids = {r["id"] for r in tables.get("kredi_kartlari", [])}
    account_ids = {r["id"] for r in tables.get("banka_hesaplari", [])}
    if str(req.card_id) not in card_ids or str(req.account_id) not in account_ids:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kart veya hesap bulunamadi.")
    paid = await ledger.adjust(str(req.card_id), "guncel_borc", -req.tutar, user_id, db)
    debited = await ledger.adjust(str(req.account_id), "bakiye", -req.tutar, user_id, db)
    if not (paid and debited):  # arada silindiyse yarim islem kalmasin (get_db geri alir)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kart veya hesap bulunamadi.")
    await db.commit()
    return {"message": "Kart odemesi islendi."}


@router.get("/export.csv")
async def export_movements(
    user_id: str = Depends(get_current_user_id), db: AsyncSession = Depends(get_db)
) -> Response:
    await set_rls_context(user_id, db)
    workspace_id, _ = await personal_workspace(user_id, db)
    tables = await rows_by_table(workspace_id, user_id, db)
    columns = ["tarih", "tur", "aciklama", "kategori", "tutar", "odeme_kaynagi", "tekrar"]
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(columns)
    for row in sorted(tables.get("gelir_gider", []), key=lambda r: str(r.get("tarih")), reverse=True):
        writer.writerow(
            [
                f"{calc.to_float(row.get(c)):.2f}".replace(".", ",") if c == "tutar" else calc.csv_safe(row.get(c))
                for c in columns
            ]
        )
    # BOM: Excel'in Turkce karakterleri dogru acmasi icin.
    return Response(
        "\ufeff" + buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="finva-hareketler.csv"'},
    )
