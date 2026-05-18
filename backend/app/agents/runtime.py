"""
Phase 3 agent runtime.

Bu katman:
- yaygin finans sorularini deterministik olarak route eder
- mevcut tablo verilerini okur
- mevcut Python tool fonksiyonlarini kullanir
- desteklenmeyen sorularda Gemini fallback'i dener
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional

import google.generativeai as genai
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.tools.portfolio_math import (
    calculate_cashflow_projection,
    calculate_maas,
    calculate_portfolio_return,
)


@dataclass
class AgentResult:
    content: str
    sources: List[str]
    tool_name: str


@dataclass
class WorkspaceContext:
    category: str
    active_modules: List[str]
    tables: List[str]


def normalize_text(value: str) -> str:
    mapping = str.maketrans(
        {
            "ç": "c",
            "ğ": "g",
            "ı": "i",
            "ö": "o",
            "ş": "s",
            "ü": "u",
            "Ç": "c",
            "Ğ": "g",
            "İ": "i",
            "I": "i",
            "Ö": "o",
            "Ş": "s",
            "Ü": "u",
        }
    )
    return value.translate(mapping).lower().strip()


def format_currency(value: float) -> str:
    text_value = f"{value:,.2f}"
    return f"₺{text_value}".replace(",", "X").replace(".", ",").replace("X", ".")


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return normalize_text(value) in {"true", "1", "evet", "yes"}
    if isinstance(value, (int, float)):
        return bool(value)
    return False


def has_all_keywords(message: str, keywords: List[str]) -> bool:
    normalized = normalize_text(message)
    return all(keyword in normalized for keyword in keywords)


def has_any_keyword(message: str, keywords: List[str]) -> bool:
    normalized = normalize_text(message)
    return any(keyword in normalized for keyword in keywords)


def format_short_date(value: str) -> str:
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return value
    months = {
        1: "Oca",
        2: "Sub",
        3: "Mar",
        4: "Nis",
        5: "May",
        6: "Haz",
        7: "Tem",
        8: "Agu",
        9: "Eyl",
        10: "Eki",
        11: "Kas",
        12: "Ara",
    }
    return f"{parsed.day} {months[parsed.month]} {parsed.year}"


def history_has_cashflow_context(history: Optional[List[Dict[str, Any]]]) -> bool:
    if not history:
        return False
    for event in reversed(history[-6:]):
        content = normalize_text(str(event.get("content", "")))
        sources = [normalize_text(str(source)) for source in event.get("sources", [])]
        if "nakit acigi" in content or "nakit akis" in content:
            return True
        if "nakit_akisi" in sources:
            return True
    return False


def is_advice_request(message: str) -> bool:
    normalized = normalize_text(message)
    advice_keywords = [
        "oner",
        "tavsiye",
        "ne yapmaliyim",
        "yorum",
        "elestirel",
        "analiz et",
        "iyilestir",
    ]
    return any(keyword in normalized for keyword in advice_keywords)


async def set_rls_context(user_id: str, db: AsyncSession) -> None:
    await db.execute(text("SELECT set_user_context(:user_id)"), {"user_id": user_id})


async def get_workspace_context(workspace_id: str, user_id: str, db: AsyncSession) -> WorkspaceContext:
    workspace_result = await db.execute(
        text(
            """
            SELECT category, active_modules
            FROM workspaces
            WHERE id = :workspace_id
              AND user_id = :user_id
            LIMIT 1
            """
        ),
        {"workspace_id": workspace_id, "user_id": user_id},
    )
    workspace_row = workspace_result.fetchone()
    if workspace_row is None:
        return WorkspaceContext(category="unknown", active_modules=[], tables=[])

    tables_result = await db.execute(
        text(
            """
            SELECT name
            FROM user_tables
            WHERE workspace_id = :workspace_id
              AND user_id = :user_id
            ORDER BY created_at ASC
            """
        ),
        {"workspace_id": workspace_id, "user_id": user_id},
    )
    table_names = [str(row[0]) for row in tables_result.fetchall()]
    return WorkspaceContext(
        category=str(workspace_row[0] or "unknown"),
        active_modules=list(workspace_row[1] or []),
        tables=table_names,
    )


async def get_table_rows(
    workspace_id: str,
    user_id: str,
    table_name: str,
    db: AsyncSession,
) -> List[Dict[str, Any]]:
    result = await db.execute(
        text(
            """
            SELECT ur.data
            FROM user_rows ur
            JOIN user_tables ut ON ut.id = ur.table_id
            WHERE ut.workspace_id = :workspace_id
              AND ut.user_id = :user_id
              AND ur.workspace_id = :workspace_id
              AND ur.user_id = :user_id
              AND ut.name = :table_name
              AND ur.is_deleted = FALSE
            ORDER BY ur.created_at ASC
            """
        ),
        {
            "workspace_id": workspace_id,
            "user_id": user_id,
            "table_name": table_name,
        },
    )
    rows = result.fetchall()
    return [row[0] if isinstance(row[0], dict) else {} for row in rows]


async def handle_total_debt(
    workspace_id: str,
    user_id: str,
    context: WorkspaceContext,
    db: AsyncSession,
) -> AgentResult:
    if context.category == "sirket" and "krediler" not in context.tables and "kredi_kartlari" not in context.tables:
        personnel = await get_table_rows(workspace_id, user_id, "personel", db)
        expenses = await get_table_rows(workspace_id, user_id, "sabit_giderler", db)

        total_net = 0.0
        total_fixed = 0.0
        active_people = 0

        for item in personnel:
            if normalize_text(str(item.get("durum", ""))) not in {"aktif", "izinde"}:
                continue
            salary = calculate_maas(float(item.get("brut_maas", 0) or 0))
            total_net += float(salary["net_maas"])
            active_people += 1

        for item in expenses:
            if normalize_text(str(item.get("durum", ""))) != "aktif":
                continue
            total_fixed += float(item.get("aylik_tutar", 0) or 0)

        operational_total = total_net + total_fixed
        return AgentResult(
            content=(
                "Bu sirket workspace'inde kredi veya kredi karti borcu kaydi gorunmuyor. "
                f"Ancak aylik operasyonel yukumlulugunuz yaklasik {format_currency(operational_total)}: "
                f"net maas odemesi {format_currency(total_net)} ve aktif sabit giderler {format_currency(total_fixed)}. "
                f"Aktif personel sayisi {active_people}."
            ),
            sources=["personel", "sabit_giderler"],
            tool_name="orchestrator",
        )

    loans = await get_table_rows(workspace_id, user_id, "krediler", db)
    cards = await get_table_rows(workspace_id, user_id, "kredi_kartlari", db)

    if not loans and not cards:
        return AgentResult(
            content=(
                "Bu soruyu cevaplamak icin aktif kredi veya kredi karti verisi bulamadim. "
                "Veri geldikten sonra toplam borcunuzu net hesaplayabilirim."
            ),
            sources=["krediler", "kredi_kartlari"],
            tool_name="sql_query_tool",
        )

    total = 0.0
    active_loans = 0
    card_count = 0

    for row in loans:
        if normalize_text(str(row.get("durum", ""))) == "aktif":
            total += float(row.get("kalan_bakiye", 0) or 0)
            active_loans += 1

    for row in cards:
        amount = float(row.get("guncel_borc", 0) or 0)
        if amount > 0:
            total += amount
            card_count += 1

    content = (
        f"Aktif kredi ve kart verilerinize gore toplam borcunuz {format_currency(total)}. "
        f"{active_loans} aktif kredi ve bakiyesi olan {card_count} kredi karti kaydi bulundu."
    )
    return AgentResult(content=content, sources=["krediler", "kredi_kartlari"], tool_name="sql_query_tool")


async def handle_portfolio_return(workspace_id: str, user_id: str, db: AsyncSession) -> AgentResult:
    positions = await get_table_rows(workspace_id, user_id, "portfoy", db)
    if not positions:
        return AgentResult(
            content="Portfoy tablonuzda hesaplama yapacak aktif pozisyon bulamadim.",
            sources=["portfoy"],
            tool_name="financial_math_tool",
        )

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


async def handle_overdue_invoices(workspace_id: str, user_id: str, db: AsyncSession) -> AgentResult:
    rows = await get_table_rows(workspace_id, user_id, "faturalar", db)
    if not rows:
        return AgentResult(
            content="Fatura tablonuzda gecikme analizi yapacak kayit bulamadim.",
            sources=["faturalar"],
            tool_name="sql_query_tool",
        )

    today = date.today()
    overdue_items: List[str] = []
    total = 0.0

    for row in rows:
        if normalize_text(str(row.get("durum", ""))) == "odendi":
            continue

        due_value = row.get("vade_tarihi")
        if not due_value:
            continue

        try:
            overdue_days = max(0, (today - date.fromisoformat(str(due_value))).days)
        except ValueError:
            continue

        row_status = normalize_text(str(row.get("durum", "")))
        if overdue_days > 0 or row_status == "gecikmis":
            amount = float(row.get("tutar", 0) or 0)
            total += amount
            overdue_items.append(
                f"{row.get('musteri_adi', 'Musteri')} - {overdue_days} gun - {format_currency(amount)}"
            )

    if overdue_items:
        content = (
            f"Gecikmis faturalarinizin toplami {format_currency(total)}. "
            f"Ilk kayitlar: {'; '.join(overdue_items[:3])}."
        )
    else:
        content = "Su anda gecikmis fatura gorunmuyor."

    return AgentResult(content=content, sources=["faturalar"], tool_name="sql_query_tool")


async def handle_cashflow_projection(workspace_id: str, user_id: str, db: AsyncSession) -> AgentResult:
    invoices = await get_table_rows(workspace_id, user_id, "faturalar", db)
    expenses = await get_table_rows(workspace_id, user_id, "sabit_giderler", db)
    personnel = await get_table_rows(workspace_id, user_id, "personel", db)
    cash_rows = await get_table_rows(workspace_id, user_id, "nakit_akisi", db)

    receivables: List[Dict[str, Any]] = []
    for item in invoices:
        if normalize_text(str(item.get("durum", ""))) == "odendi":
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
        if normalize_text(str(item.get("durum", ""))) != "aktif":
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
        if normalize_text(str(item.get("durum", ""))) in {"ayrildi", "ayrildi"}:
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
        if normalize_text(str(item.get("tur", ""))) == "giris":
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
            "30 gunluk projeksiyonda nakit acigi riski var. "
            f"En dusuk nokta {min_point['tarih']} tarihinde {format_currency(min_point['kumulatif'])}."
        )
    else:
        content = "30 gunluk projeksiyonda kritik nakit acigi gorunmuyor."

    return AgentResult(
        content=content,
        sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"],
        tool_name="financial_math_tool",
    )


async def handle_cashflow_advice(workspace_id: str, user_id: str, db: AsyncSession) -> AgentResult:
    invoices = await get_table_rows(workspace_id, user_id, "faturalar", db)
    expenses = await get_table_rows(workspace_id, user_id, "sabit_giderler", db)
    personnel = await get_table_rows(workspace_id, user_id, "personel", db)
    cash_rows = await get_table_rows(workspace_id, user_id, "nakit_akisi", db)

    receivables: List[Dict[str, Any]] = []
    overdue_total = 0.0
    overdue_items: List[Dict[str, Any]] = []
    today = date.today()

    for item in invoices:
        if normalize_text(str(item.get("durum", ""))) == "odendi":
            continue
        due_date = str(item.get("vade_tarihi") or "")
        amount = float(item.get("tutar", 0) or 0)
        receivables.append(
            {
                "tutar": amount,
                "beklenen_tarih": due_date,
                "aciklama": item.get("musteri_adi") or item.get("fatura_no") or "Tahsilat",
            }
        )
        try:
            overdue_days = max(0, (today - date.fromisoformat(due_date)).days)
        except ValueError:
            overdue_days = 0
        row_status = normalize_text(str(item.get("durum", "")))
        if overdue_days > 0 or row_status == "gecikmis":
            overdue_total += amount
            overdue_items.append(
                {
                    "musteri": item.get("musteri_adi") or "Musteri",
                    "tutar": amount,
                    "gun": overdue_days,
                }
            )

    planned_payments: List[Dict[str, Any]] = []
    fixed_total = 0.0
    for item in expenses:
        if normalize_text(str(item.get("durum", ""))) != "aktif":
            continue
        fixed_total += float(item.get("aylik_tutar", 0) or 0)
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

    payroll_total = 0.0
    salary_date = date(today.year, today.month, 1)
    if salary_date < today:
        salary_date = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)

    for item in personnel:
        if normalize_text(str(item.get("durum", ""))) in {"ayrildi", "ayrildi"}:
            continue
        salary = calculate_maas(float(item.get("brut_maas", 0) or 0))
        payroll_total += float(salary["net_maas"])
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
        if normalize_text(str(item.get("tur", ""))) == "giris":
            current_cash += amount
        else:
            current_cash -= amount

    projection = calculate_cashflow_projection(
        bekleyen_tahsilatlar=receivables,
        planlanan_odemeler=planned_payments,
        baslangic_kasasi=current_cash,
        gun_sayisi=30,
    )

    min_point = projection.get("min_bakiye") or {"tarih": today.isoformat(), "kumulatif": current_cash}
    worst_date = format_short_date(str(min_point["tarih"]))
    worst_balance = format_currency(float(min_point["kumulatif"]))
    top_overdues = sorted(overdue_items, key=lambda row: row["tutar"], reverse=True)[:2]
    overdue_hint = ", ".join(
        f"{row['musteri']} {format_currency(row['tutar'])}" for row in top_overdues
    ) or "gecikmis tahsilat bulunmuyor"

    content = (
        f"Nakit aciginiz kritik esikte; en dusuk nokta {worst_date} tarihinde {worst_balance}. "
        f"Bu tabloda ilk baski maas odemeleri {format_currency(payroll_total)} ve aktif sabit giderler {format_currency(fixed_total)}. "
        f"Gecikmis tahsilatlarin toplami {format_currency(overdue_total)}; once {overdue_hint} tahsilatini hizlandirin. "
        "Ikinci olarak 7-10 gun icinde zorunlu olmayan giderleri erteleyin veya parcali odeyin. "
        "Ucuncu olarak maas, SGK ve buyuk gider cikislarini tahsilat tarihleriyle yeniden takvimleyin; gerekirse kisa vadeli tahsilat avansi veya limit tamponu olusturun."
    )
    return AgentResult(
        content=content,
        sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"],
        tool_name="financial_math_tool",
    )


async def handle_total_net_payroll(workspace_id: str, user_id: str, db: AsyncSession) -> AgentResult:
    personnel = await get_table_rows(workspace_id, user_id, "personel", db)
    if not personnel:
        return AgentResult(
            content="Personel tablosunda net odeme hesabi yapacak aktif kayit bulamadim.",
            sources=["personel"],
            tool_name="financial_math_tool",
        )

    total_net = 0.0
    total_employer_cost = 0.0
    active_count = 0

    for item in personnel:
        if normalize_text(str(item.get("durum", ""))) not in {"aktif", "izinde"}:
            continue
        salary = calculate_maas(float(item.get("brut_maas", 0) or 0))
        total_net += float(salary["net_maas"])
        total_employer_cost += float(salary["toplam_isveren_maliyeti"])
        active_count += 1

    if active_count == 0:
        return AgentResult(
            content="Aktif personel kaydi bulunmadigi icin net odeme hesabi yapamadim.",
            sources=["personel"],
            tool_name="financial_math_tool",
        )

    content = (
        f"Aktif {active_count} personel kaydina gore aylik toplam net maas odemeniz {format_currency(total_net)}. "
        f"Toplam isveren maliyeti ise {format_currency(total_employer_cost)}."
    )
    return AgentResult(content=content, sources=["personel"], tool_name="financial_math_tool")


def build_gemini_prompt(message: str, context: WorkspaceContext) -> str:
    tables = ", ".join(context.tables) if context.tables else "tablo bulunamadi"
    modules = ", ".join(context.active_modules) if context.active_modules else "modul bulunamadi"
    return (
        "Sen Finva'nin finansal asistanisin. "
        "Turkce, kisa ve dogal cevap ver. "
        "Veritabanindan cekmedigin hicbir sayisal bilgiyi uydurma. "
        "Eger soru mevcut tool'larla cevaplanamiyorsa bunu acikca soyle ve kullaniciyi uygun soruya yonlendir.\n\n"
        f"Workspace kategorisi: {context.category}\n"
        f"Aktif moduller: {modules}\n"
        f"Erisilebilir tablolar: {tables}\n"
        "Desteklenen dogrudan hesaplar: toplam borc, portfoy getirisi, gecikmis faturalar, nakit akisi, personel net maas toplami.\n"
        f"Kullanici mesaji: {message}"
    )


def try_gemini_fallback(message: str, context: WorkspaceContext) -> str | None:
    if not settings.GEMINI_API_KEY:
        return None

    genai.configure(api_key=settings.GEMINI_API_KEY)
    prompt = build_gemini_prompt(message, context)
    model_names = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-flash-latest"]

    for model_name in model_names:
        try:
            model = genai.GenerativeModel(model_name=model_name)
            response = model.generate_content(prompt)
            text_value = (response.text or "").strip()
            if text_value:
                return text_value
        except Exception:
            continue

    return None


def is_greeting(message: str) -> bool:
    normalized = normalize_text(message)
    greetings = {"selam", "merhaba", "nasilsin", "iyi misin", "gunaydin", "iyi aksamlar"}
    return normalized in greetings


async def generate_agent_reply(
    message: str,
    workspace_id: str,
    user_id: str,
    db: AsyncSession,
    history: Optional[List[Dict[str, Any]]] = None,
) -> AgentResult:
    await set_rls_context(user_id, db)
    context = await get_workspace_context(workspace_id, user_id, db)
    normalized = normalize_text(message)

    if is_greeting(message):
        gemini_reply = try_gemini_fallback(message, context)
        return AgentResult(
            content=gemini_reply or "Iyiyim, buradayim. Finans verilerinizi birlikte inceleyebiliriz.",
            sources=[],
            tool_name="orchestrator",
        )

    if "portfoy" in normalized and "getiri" in normalized:
        return await handle_portfolio_return(workspace_id, user_id, db)

    if "gecik" in normalized and "fatura" in normalized:
        return await handle_overdue_invoices(workspace_id, user_id, db)

    if "nakit" in normalized and "akis" in normalized and is_advice_request(message):
        return await handle_cashflow_advice(workspace_id, user_id, db)

    if "nakit" in normalized and "akis" in normalized:
        return await handle_cashflow_projection(workspace_id, user_id, db)

    if is_advice_request(message) and history_has_cashflow_context(history):
        return await handle_cashflow_advice(workspace_id, user_id, db)

    if ("net" in normalized and "odeme" in normalized) or ("maas" in normalized and has_any_keyword(message, ["toplam", "aylik", "net"])):
        if context.category == "sirket" and "personel" in context.tables:
            return await handle_total_net_payroll(workspace_id, user_id, db)

    if has_all_keywords(message, ["toplam", "borc"]) or has_all_keywords(message, ["borcum", "ne", "kadar"]):
        return await handle_total_debt(workspace_id, user_id, context, db)

    gemini_reply = try_gemini_fallback(message, context)
    if gemini_reply:
        return AgentResult(content=gemini_reply, sources=[], tool_name="gemini_orchestrator")

    return AgentResult(
        content=(
            "Bu soru icin henuz ozel bir tool route'u yok. "
            "Su an toplam borc, portfoy getirisi, gecikmis faturalar, nakit akisi ve personel net odeme toplami sorulari destekleniyor."
        ),
        sources=[],
        tool_name="orchestrator",
    )
