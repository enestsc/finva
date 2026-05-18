"""
Phase 3 ilk dilim icin hafif agent runtime.

Gercek LLM orchestrator yerine:
- yaygin finans sorularini route eder
- mevcut tablo verilerini okur
- mevcut Python tool fonksiyonlarini kullanir
- WebSocket katmanina standart event cevabi uretir
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.tools.portfolio_math import calculate_cashflow_projection, calculate_maas, calculate_portfolio_return


@dataclass
class AgentResult:
    content: str
    sources: List[str]
    tool_name: str


async def set_rls_context(user_id: str, db: AsyncSession) -> None:
    await db.execute(text("SELECT set_user_context(:user_id)"), {"user_id": user_id})


async def get_table_rows(workspace_id: str, table_name: str, db: AsyncSession) -> List[Dict[str, Any]]:
    result = await db.execute(
        text(
            """
            SELECT ur.data
            FROM user_rows ur
            JOIN user_tables ut ON ut.id = ur.table_id
            WHERE ut.workspace_id = :ws_id
              AND ut.name = :table_name
              AND ur.is_deleted = FALSE
            ORDER BY ur.created_at ASC
            """
        ),
        {"ws_id": workspace_id, "table_name": table_name},
    )
    rows = result.fetchall()
    return [row[0] if isinstance(row[0], dict) else {} for row in rows]


def format_currency(value: float) -> str:
    text_value = f"{value:,.2f}"
    return f"₺{text_value}".replace(",", "X").replace(".", ",").replace("X", ".")


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "evet", "yes"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


def should_handle(message: str, keywords: List[str]) -> bool:
    lowered = message.lower()
    return all(keyword in lowered for keyword in keywords)


async def handle_total_debt(workspace_id: str, db: AsyncSession) -> AgentResult:
    loans = await get_table_rows(workspace_id, "krediler", db)
    cards = await get_table_rows(workspace_id, "kredi_kartlari", db)
    total = 0.0
    active_loans = 0
    for row in loans:
        if row.get("durum") == "Aktif":
            total += float(row.get("kalan_bakiye", 0) or 0)
            active_loans += 1
    for row in cards:
        total += float(row.get("guncel_borc", 0) or 0)

    content = (
        f"Aktif kredi ve kart verilerinize gore toplam borcunuz {format_currency(total)}. "
        f"Aktif kredi sayiniz {active_loans}."
    )
    return AgentResult(content=content, sources=["krediler", "kredi_kartlari"], tool_name="sql_query_tool")


async def handle_portfolio_return(workspace_id: str, db: AsyncSession) -> AgentResult:
    positions = await get_table_rows(workspace_id, "portfoy", db)
    mapped = []
    for row in positions:
        mapped.append(
            {
                "varlik_adi": row.get("varlik_adi", ""),
                "varlik_turu": row.get("varlik_turu", ""),
                "miktar": float(row.get("miktar", 0) or 0),
                "alis_fiyati": float(row.get("alis_fiyati", 0) or 0),
                "guncel_fiyat": float(row.get("guncel_fiyat", 0) or 0),
            }
        )
    result = calculate_portfolio_return(mapped)
    content = (
        f"Portfoy verilerinize gore guncel toplam deger {format_currency(result['toplam_deger'])}. "
        f"Toplam getiri orani %{str(result['getiri_yuzdesi']).replace('.', ',')}."
    )
    return AgentResult(content=content, sources=["portfoy"], tool_name="financial_math_tool")


async def handle_overdue_invoices(workspace_id: str, db: AsyncSession) -> AgentResult:
    rows = await get_table_rows(workspace_id, "faturalar", db)
    today = date.today()
    overdue_items: List[str] = []
    total = 0.0
    for row in rows:
        if row.get("durum") == "Ödendi":
            continue
        due_value = row.get("vade_tarihi")
        if not due_value:
            continue
        try:
            overdue_days = max(0, (today - date.fromisoformat(str(due_value))).days)
        except ValueError:
            continue
        if overdue_days > 0 or row.get("durum") == "Gecikmiş":
            amount = float(row.get("tutar", 0) or 0)
            total += amount
            overdue_items.append(f"{row.get('musteri_adi', 'Musteri')} - {overdue_days} gun - {format_currency(amount)}")

    if overdue_items:
        content = (
            f"Gecikmis faturalarinizin toplami {format_currency(total)}. "
            f"Ilk kayitlar: {'; '.join(overdue_items[:3])}."
        )
    else:
        content = "Su anda gecikmis fatura gorunmuyor."
    return AgentResult(content=content, sources=["faturalar"], tool_name="sql_query_tool")


async def handle_cashflow_projection(workspace_id: str, db: AsyncSession) -> AgentResult:
    invoices = await get_table_rows(workspace_id, "faturalar", db)
    expenses = await get_table_rows(workspace_id, "sabit_giderler", db)
    personnel = await get_table_rows(workspace_id, "personel", db)
    cash_rows = await get_table_rows(workspace_id, "nakit_akisi", db)

    receivables: List[Dict[str, Any]] = []
    for item in invoices:
        if item.get("durum") == "Ödendi":
            continue
        receivables.append(
            {
                "tutar": float(item.get("tutar", 0) or 0),
                "beklenen_tarih": item.get("vade_tarihi"),
                "aciklama": item.get("musteri_adi") or item.get("fatura_no") or "Tahsilat",
            }
        )

    planned_payments: List[Dict[str, Any]] = []
    today = date.today()
    for item in expenses:
        if item.get("durum") != "Aktif":
            continue
        day = min(max(int(item.get("odeme_gunu", 1) or 1), 1), 28)
        payment_date = date(today.year, today.month, day)
        if payment_date < today:
            if today.month == 12:
                payment_date = date(today.year + 1, 1, day)
            else:
                payment_date = date(today.year, today.month + 1, day)
        planned_payments.append(
            {
                "tutar": float(item.get("aylik_tutar", 0) or 0),
                "odeme_tarihi": payment_date.isoformat(),
                "aciklama": item.get("gider_adi") or "Sabit gider",
            }
        )

    salary_date = date(today.year, today.month, 1)
    if salary_date < today:
        salary_date = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)

    for item in personnel:
        if item.get("durum") in {"Ayrıldı", "Ayrildi"}:
            continue
        salary = calculate_maas(float(item.get("brut_maas", 0) or 0))
        planned_payments.append(
            {
                "tutar": salary["net_maas"],
                "odeme_tarihi": salary_date.isoformat(),
                "aciklama": f"Maas - {item.get('ad_soyad') or 'Calisan'}",
            }
        )

    current_cash = 0.0
    for item in cash_rows:
        if not parse_bool(item.get("gerceklesti")):
            continue
        amount = float(item.get("tutar", 0) or 0)
        if item.get("tur") == "Giriş":
            current_cash += amount
        else:
            current_cash -= amount

    projection = calculate_cashflow_projection(
        bekleyen_tahsilatlar=receivables,
        planlanan_odemeler=planned_payments,
        baslangic_kasasi=current_cash,
        gun_sayisi=30,
    )
    min_point = projection.get("min_bakiye")
    if projection["nakit_acigi_var_mi"] and min_point:
        content = (
            f"30 gunluk projeksiyonda nakit acigi riski var. "
            f"En dusuk nokta {min_point['tarih']} tarihinde {format_currency(min_point['kumulatif'])}."
        )
    else:
        content = "30 gunluk projeksiyonda kritik nakit acigi gorunmuyor."
    return AgentResult(content=content, sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"], tool_name="financial_math_tool")


async def generate_agent_reply(message: str, workspace_id: str, user_id: str, db: AsyncSession) -> AgentResult:
    await set_rls_context(user_id, db)
    if should_handle(message, ["toplam", "borc"]):
        return await handle_total_debt(workspace_id, db)
    if "portfoy" in message.lower() and "getiri" in message.lower():
        return await handle_portfolio_return(workspace_id, db)
    if "gecik" in message.lower() and "fatura" in message.lower():
        return await handle_overdue_invoices(workspace_id, db)
    if "nakit" in message.lower() and "akis" in message.lower():
        return await handle_cashflow_projection(workspace_id, db)
    return AgentResult(
        content=(
            "Bu ilk Phase 3 diliminde temel finans sorularini yanitliyorum. "
            "Su an toplam borc, portfoy getirisi, gecikmis faturalar ve nakit akisi projeksiyonu sorulari calisiyor."
        ),
        sources=[],
        tool_name="orchestrator",
    )
