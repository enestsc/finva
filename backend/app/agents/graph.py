"""
LangGraph orchestrator for Phase 3.
"""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Literal, Optional, TypedDict

import google.generativeai as genai
from langgraph.graph import END, StateGraph
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.schema_cache import (
    WorkspaceContext,
    get_workspace_context_cached,
    get_workspace_schema_cached,
    set_rls_context,
)
from app.agents.types import AgentResult
from app.core.config import settings
from app.tools.portfolio_math import calculate_cashflow_projection, calculate_maas, calculate_portfolio_return


class OrchestratorState(TypedDict, total=False):
    message: str
    user_id: str
    workspace_id: str
    db: AsyncSession
    history: List[Dict[str, Any]]
    context: WorkspaceContext
    schema: Dict[str, Any]
    route: str
    result: AgentResult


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
    for event in reversed(history[-8:]):
        content = normalize_text(str(event.get("content", "")))
        sources = [normalize_text(str(source)) for source in event.get("sources", [])]
        if "nakit acigi" in content or "nakit akis" in content:
            return True
        if "nakit_akisi" in sources:
            return True
    return False


def is_advice_request(message: str) -> bool:
    normalized = normalize_text(message)
    advice_keywords = ["oner", "tavsiye", "ne yapmaliyim", "yorum", "elestirel", "analiz", "iyilestir"]
    return any(keyword in normalized for keyword in advice_keywords)


def is_greeting(message: str) -> bool:
    normalized = normalize_text(message)
    greetings = {"selam", "merhaba", "nasilsin", "iyi misin", "gunaydin", "iyi aksamlar"}
    return normalized in greetings


def build_gemini_prompt(message: str, context: WorkspaceContext, schema: Dict[str, Any]) -> str:
    tables = ", ".join(context.tables) if context.tables else "tablo bulunamadi"
    modules = ", ".join(context.active_modules) if context.active_modules else "modul bulunamadi"
    schema_lines = []
    for table_name, info in schema.items():
        cols = ", ".join(col["name"] for col in info.get("columns", []))
        schema_lines.append(f"- {table_name}: {cols}")
    schema_text = "\n".join(schema_lines) if schema_lines else "- tablo yok"
    return (
        "Sen Finva'nin finansal asistanisin. Turkce, kisa ve yardimci cevap ver. "
        "Veritabanindan cekmedigin hicbir sayisal bilgiyi uydurma. Sayisal sonuc gerekiyorsa kullaniciyi uygun soruya yonlendir. "
        "Belirli hisse al/sat tavsiyesi verme.\n\n"
        f"Workspace kategorisi: {context.category}\n"
        f"Aktif moduller: {modules}\n"
        f"Erisilebilir tablolar: {tables}\n"
        f"Schema:\n{schema_text}\n\n"
        f"Kullanici mesaji: {message}"
    )


def try_gemini_fallback(message: str, context: WorkspaceContext, schema: Dict[str, Any]) -> str | None:
    if not settings.GEMINI_API_KEY:
        return None
    genai.configure(api_key=settings.GEMINI_API_KEY)
    prompt = build_gemini_prompt(message, context, schema)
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


async def get_table_rows(workspace_id: str, user_id: str, table_name: str, db: AsyncSession) -> List[Dict[str, Any]]:
    result = await db.execute(
        text(
            """
            SELECT ur.id, ur.data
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
        {"workspace_id": workspace_id, "user_id": user_id, "table_name": table_name},
    )
    return [
        {
            "id": str(row[0]),
            **(row[1] if isinstance(row[1], dict) else {}),
        }
        for row in result.fetchall()
    ]


async def create_notification(user_id: str, workspace_id: str, title: str, body: str, priority: str, db: AsyncSession) -> None:
    await db.execute(
        text(
            """
            INSERT INTO notifications (user_id, workspace_id, type, title, body, priority, metadata)
            VALUES (:user_id, :workspace_id, 'agent', :title, :body, :priority, cast(:metadata as jsonb))
            """
        ),
        {
            "user_id": user_id,
            "workspace_id": workspace_id,
            "title": title,
            "body": body,
            "priority": priority,
            "metadata": json.dumps({"source": "agent"}),
        },
    )


async def create_approval_request(
    action: Literal["UPDATE", "DELETE"],
    table_id: str,
    row_id: str,
    workspace_id: str,
    user_id: str,
    change_data: Dict[str, Any],
    explanation: str,
    row_preview: Dict[str, Any],
    table_display_name: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    result = await db.execute(
        text(
            """
            INSERT INTO approval_requests
            (user_id, workspace_id, session_id, action, table_id, row_id, change_data, explanation, status)
            VALUES
            (:user_id, :workspace_id, :session_id, :action, :table_id, :row_id, cast(:change_data as jsonb), :explanation, 'pending')
            RETURNING id, created_at
            """
        ),
        {
            "user_id": user_id,
            "workspace_id": workspace_id,
            "session_id": str(uuid.uuid4()),
            "action": action,
            "table_id": table_id,
            "row_id": row_id,
            "change_data": json.dumps(change_data),
            "explanation": explanation,
        },
    )
    row = result.fetchone()
    await db.commit()
    return {
        "approval_id": str(row[0]),
        "status": "pending",
        "created_at": row[1].isoformat() if row[1] else "",
        "row_preview": row_preview,
        "change_data": change_data,
        "table_display_name": table_display_name,
        "explanation": explanation,
    }


def pick_best_row(rows: List[Dict[str, Any]], message: str, candidate_fields: List[str]) -> Optional[Dict[str, Any]]:
    normalized = normalize_text(message)
    best_score = 0
    best_row: Optional[Dict[str, Any]] = None
    for row in rows:
        score = 0
        for field in candidate_fields:
            value = str(row.get(field, "") or "")
            if not value:
                continue
            tokens = normalize_text(value).split()
            if normalize_text(value) in normalized:
                score += 5
            score += sum(1 for token in tokens if token and token in normalized)
        if score > best_score:
            best_score = score
            best_row = row
    return best_row if best_score > 0 else None


async def handle_write_intent(state: OrchestratorState) -> AgentResult:
    message = state["message"]
    workspace_id = state["workspace_id"]
    user_id = state["user_id"]
    db = state["db"]
    schema = state["schema"]
    normalized = normalize_text(message)

    write_specs = [
        {
            "table_name": "faturalar",
            "display_name": "Faturalar",
            "fields": ["musteri_adi", "fatura_no"],
            "action": "UPDATE",
            "change_data": {"durum": "Ödendi"},
            "intent_keywords": ["odendi", "isaretle"],
            "explanation": "Secilen faturayi odendi olarak isaretleyecegim.",
        },
        {
            "table_name": "krediler",
            "display_name": "Krediler",
            "fields": ["banka"],
            "action": "UPDATE",
            "change_data": {"durum": "Ödendi"},
            "intent_keywords": ["odendi", "isaretle"],
            "explanation": "Secilen krediyi odendi olarak isaretleyecegim.",
        },
        {
            "table_name": "sabit_giderler",
            "display_name": "Sabit Giderler",
            "fields": ["gider_adi"],
            "action": "DELETE",
            "change_data": {},
            "intent_keywords": ["sil"],
            "explanation": "Secilen sabit gider kaydini silecegim.",
        },
        {
            "table_name": "personel",
            "display_name": "Personel",
            "fields": ["ad_soyad"],
            "action": "DELETE",
            "change_data": {},
            "intent_keywords": ["sil"],
            "explanation": "Secilen personel kaydini silecegim.",
        },
    ]

    for spec in write_specs:
        if spec["table_name"] not in schema:
            continue
        if not all(keyword in normalized for keyword in spec["intent_keywords"]):
            continue
        rows = await get_table_rows(workspace_id, user_id, spec["table_name"], db)
        target = pick_best_row(rows, message, spec["fields"])
        if not target:
            continue
        approval = await create_approval_request(
            action=spec["action"],  # type: ignore[arg-type]
            table_id=schema[spec["table_name"]]["table_id"],
            row_id=target["id"],
            workspace_id=workspace_id,
            user_id=user_id,
            change_data=spec["change_data"],
            explanation=spec["explanation"],
            row_preview={key: value for key, value in target.items() if key != "id"},
            table_display_name=spec["display_name"],
            db=db,
        )
        return AgentResult(
            content=f"Bu islem icin onay gerekiyor. {spec['explanation']}",
            sources=[spec["table_name"]],
            tool_name="request_approval_tool",
            metadata={"approval": approval},
        )

    return AgentResult(
        content=(
            "Write isteginizi anladim ama hangi kaydi degistirecegimi netlestiremedim. "
            "Lutfen kayit adini veya fatura numarasini daha acik yazar misiniz?"
        ),
        sources=[],
        tool_name="request_approval_tool",
    )


async def handle_total_debt(state: OrchestratorState) -> AgentResult:
    workspace_id = state["workspace_id"]
    user_id = state["user_id"]
    db = state["db"]
    context = state["context"]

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
            tool_name="sql_query_tool",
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
    return AgentResult(
        content=(
            f"Aktif kredi ve kart verilerinize gore toplam borcunuz {format_currency(total)}. "
            f"{active_loans} aktif kredi ve bakiyesi olan {card_count} kredi karti kaydi bulundu."
        ),
        sources=["krediler", "kredi_kartlari"],
        tool_name="sql_query_tool",
    )


async def handle_portfolio_return(state: OrchestratorState) -> AgentResult:
    rows = await get_table_rows(state["workspace_id"], state["user_id"], "portfoy", state["db"])
    if not rows:
        return AgentResult(
            content="Portfoy tablonuzda hesaplama yapacak aktif pozisyon bulamadim.",
            sources=["portfoy"],
            tool_name="financial_math_tool",
        )
    mapped = [
        {
            "varlik_adi": row.get("varlik_adi", ""),
            "varlik_turu": row.get("varlik_turu", ""),
            "miktar": float(row.get("miktar", 0) or 0),
            "alis_fiyati": float(row.get("alis_fiyati", 0) or 0),
            "guncel_fiyat": float(row.get("guncel_fiyat", 0) or 0),
        }
        for row in rows
    ]
    result = calculate_portfolio_return(mapped)
    return AgentResult(
        content=(
            f"Portfoy verilerinize gore guncel toplam deger {format_currency(result['toplam_deger'])}. "
            f"Toplam getiri orani %{str(result['getiri_yuzdesi']).replace('.', ',')}."
        ),
        sources=["portfoy"],
        tool_name="financial_math_tool",
    )


async def handle_overdue_invoices(state: OrchestratorState) -> AgentResult:
    rows = await get_table_rows(state["workspace_id"], state["user_id"], "faturalar", state["db"])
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
        await create_notification(
            user_id=state["user_id"],
            workspace_id=state["workspace_id"],
            title="Gecikmis faturalar var",
            body=f"Gecikmis fatura toplami {format_currency(total)}.",
            priority="high",
            db=state["db"],
        )
        await state["db"].commit()
        content = f"Gecikmis faturalarinizin toplami {format_currency(total)}. Ilk kayitlar: {'; '.join(overdue_items[:3])}."
    else:
        content = "Su anda gecikmis fatura gorunmuyor."
    return AgentResult(content=content, sources=["faturalar"], tool_name="sql_query_tool")


async def build_cashflow_payload(state: OrchestratorState) -> Dict[str, Any]:
    workspace_id = state["workspace_id"]
    user_id = state["user_id"]
    db = state["db"]
    invoices = await get_table_rows(workspace_id, user_id, "faturalar", db)
    expenses = await get_table_rows(workspace_id, user_id, "sabit_giderler", db)
    personnel = await get_table_rows(workspace_id, user_id, "personel", db)
    cash_rows = await get_table_rows(workspace_id, user_id, "nakit_akisi", db)

    receivables: List[Dict[str, Any]] = []
    planned_payments: List[Dict[str, Any]] = []
    overdue_total = 0.0
    overdue_items: List[Dict[str, Any]] = []
    fixed_total = 0.0
    payroll_total = 0.0
    today = date.today()

    for item in invoices:
        if normalize_text(str(item.get("durum", ""))) == "odendi":
            continue
        due_date = str(item.get("vade_tarihi") or "")
        amount = float(item.get("tutar", 0) or 0)
        receivables.append(
            {"tutar": amount, "beklenen_tarih": due_date, "aciklama": item.get("musteri_adi") or item.get("fatura_no") or "Tahsilat"}
        )
        try:
            overdue_days = max(0, (today - date.fromisoformat(due_date)).days)
        except ValueError:
            overdue_days = 0
        if overdue_days > 0 or normalize_text(str(item.get("durum", ""))) == "gecikmis":
            overdue_total += amount
            overdue_items.append({"musteri": item.get("musteri_adi") or "Musteri", "tutar": amount, "gun": overdue_days})

    for item in expenses:
        if normalize_text(str(item.get("durum", ""))) != "aktif":
            continue
        fixed_total += float(item.get("aylik_tutar", 0) or 0)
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
        payroll_total += float(salary["net_maas"])
        planned_payments.append(
            {"tutar": salary["net_maas"], "odeme_tarihi": salary_date.isoformat(), "aciklama": f"Maas - {item.get('ad_soyad') or 'Calisan'}"}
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
    return {
        "projection": projection,
        "overdue_total": overdue_total,
        "overdue_items": overdue_items,
        "fixed_total": fixed_total,
        "payroll_total": payroll_total,
    }


async def handle_cashflow_projection(state: OrchestratorState) -> AgentResult:
    payload = await build_cashflow_payload(state)
    projection = payload["projection"]
    min_point = projection.get("min_bakiye")
    if projection["nakit_acigi_var_mi"] and min_point:
        await create_notification(
            user_id=state["user_id"],
            workspace_id=state["workspace_id"],
            title="Nakit acigi riski",
            body=f"{format_short_date(str(min_point['tarih']))} tarihinde {format_currency(float(min_point['kumulatif']))} seviye gorunuyor.",
            priority="high",
            db=state["db"],
        )
        await state["db"].commit()
        content = f"30 gunluk projeksiyonda nakit acigi riski var. En dusuk nokta {min_point['tarih']} tarihinde {format_currency(float(min_point['kumulatif']))}."
    else:
        content = "30 gunluk projeksiyonda kritik nakit acigi gorunmuyor."
    return AgentResult(content=content, sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"], tool_name="financial_math_tool")


async def handle_cashflow_advice(state: OrchestratorState) -> AgentResult:
    payload = await build_cashflow_payload(state)
    projection = payload["projection"]
    min_point = projection.get("min_bakiye") or {"tarih": date.today().isoformat(), "kumulatif": 0.0}
    top_overdues = sorted(payload["overdue_items"], key=lambda row: row["tutar"], reverse=True)[:2]
    overdue_hint = ", ".join(f"{row['musteri']} {format_currency(row['tutar'])}" for row in top_overdues) or "gecikmis tahsilat bulunmuyor"
    content = (
        f"Nakit aciginiz kritik esikte; en dusuk nokta {format_short_date(str(min_point['tarih']))} tarihinde {format_currency(float(min_point['kumulatif']))}. "
        f"Bu tabloda ilk baski maas odemeleri {format_currency(payload['payroll_total'])} ve aktif sabit giderler {format_currency(payload['fixed_total'])}. "
        f"Gecikmis tahsilatlarin toplami {format_currency(payload['overdue_total'])}; once {overdue_hint} tahsilatini hizlandirin. "
        "Ikinci olarak 7-10 gun icinde zorunlu olmayan giderleri erteleyin veya parcali odeyin. "
        "Ucuncu olarak maas, SGK ve buyuk gider cikislarini tahsilat tarihleriyle yeniden takvimleyin; gerekirse kisa vadeli tahsilat avansi veya limit tamponu olusturun."
    )
    return AgentResult(content=content, sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"], tool_name="business_analysis_tool")


async def handle_total_net_payroll(state: OrchestratorState) -> AgentResult:
    personnel = await get_table_rows(state["workspace_id"], state["user_id"], "personel", state["db"])
    if not personnel:
        return AgentResult(content="Personel tablosunda net odeme hesabi yapacak aktif kayit bulamadim.", sources=["personel"], tool_name="financial_math_tool")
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
        return AgentResult(content="Aktif personel kaydi bulunmadigi icin net odeme hesabi yapamadim.", sources=["personel"], tool_name="financial_math_tool")
    return AgentResult(
        content=f"Aktif {active_count} personel kaydina gore aylik toplam net maas odemeniz {format_currency(total_net)}. Toplam isveren maliyeti ise {format_currency(total_employer_cost)}.",
        sources=["personel"],
        tool_name="financial_math_tool",
    )


async def load_context_node(state: OrchestratorState) -> OrchestratorState:
    await set_rls_context(state["user_id"], state["db"])
    return {
        "context": await get_workspace_context_cached(state["workspace_id"], state["user_id"], state["db"]),
        "schema": await get_workspace_schema_cached(state["workspace_id"], state["user_id"], state["db"]),
    }


async def route_intent_node(state: OrchestratorState) -> OrchestratorState:
    message = state["message"]
    normalized = normalize_text(message)
    if is_greeting(message):
        route = "smalltalk"
    elif has_any_keyword(message, ["isaretle", "sil", "guncelle"]) and has_any_keyword(message, ["odendi", "fatura", "gider", "personel", "kredi"]):
        route = "approval"
    elif "portfoy" in normalized and "getiri" in normalized:
        route = "portfolio"
    elif "gecik" in normalized and "fatura" in normalized:
        route = "overdue"
    elif "nakit" in normalized and "akis" in normalized and is_advice_request(message):
        route = "cashflow_advice"
    elif "nakit" in normalized and "akis" in normalized:
        route = "cashflow_projection"
    elif is_advice_request(message) and history_has_cashflow_context(state.get("history")):
        route = "cashflow_advice"
    elif ("net" in normalized and "odeme" in normalized) or ("maas" in normalized and has_any_keyword(message, ["toplam", "aylik", "net"])):
        route = "net_payroll"
    elif has_all_keywords(message, ["toplam", "borc"]) or has_all_keywords(message, ["borcum", "ne", "kadar"]):
        route = "debt"
    else:
        route = "fallback"
    return {"route": route}


def next_node(state: OrchestratorState) -> str:
    route = state["route"]
    mapping = {
        "approval": "approval_node",
        "portfolio": "portfolio_node",
        "overdue": "overdue_node",
        "cashflow_advice": "cashflow_advice_node",
        "cashflow_projection": "cashflow_projection_node",
        "net_payroll": "net_payroll_node",
        "debt": "debt_node",
        "smalltalk": "fallback_node",
        "fallback": "fallback_node",
    }
    return mapping.get(route, "fallback_node")


async def approval_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_write_intent(state)}


async def debt_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_total_debt(state)}


async def portfolio_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_portfolio_return(state)}


async def overdue_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_overdue_invoices(state)}


async def cashflow_projection_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_cashflow_projection(state)}


async def cashflow_advice_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_cashflow_advice(state)}


async def net_payroll_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_total_net_payroll(state)}


async def fallback_node(state: OrchestratorState) -> OrchestratorState:
    gemini_reply = try_gemini_fallback(state["message"], state["context"], state["schema"])
    return {
        "result": AgentResult(
            content=gemini_reply or (
                "Bu soru icin henuz ozel bir tool route'u yok. "
                "Su an toplam borc, portfoy getirisi, gecikmis faturalar, nakit akisi, personel net odeme toplami ve onayli write akislarini destekliyorum."
            ),
            sources=[],
            tool_name="gemini_orchestrator" if gemini_reply else "orchestrator",
        )
    }


def build_graph():
    graph = StateGraph(OrchestratorState)
    graph.add_node("load_context", load_context_node)
    graph.add_node("route_intent", route_intent_node)
    graph.add_node("approval_node", approval_node)
    graph.add_node("debt_node", debt_node)
    graph.add_node("portfolio_node", portfolio_node)
    graph.add_node("overdue_node", overdue_node)
    graph.add_node("cashflow_projection_node", cashflow_projection_node)
    graph.add_node("cashflow_advice_node", cashflow_advice_node)
    graph.add_node("net_payroll_node", net_payroll_node)
    graph.add_node("fallback_node", fallback_node)
    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "route_intent")
    graph.add_conditional_edges("route_intent", next_node)
    graph.add_edge("approval_node", END)
    graph.add_edge("debt_node", END)
    graph.add_edge("portfolio_node", END)
    graph.add_edge("overdue_node", END)
    graph.add_edge("cashflow_projection_node", END)
    graph.add_edge("cashflow_advice_node", END)
    graph.add_edge("net_payroll_node", END)
    graph.add_edge("fallback_node", END)
    return graph.compile()


_GRAPH = build_graph()


async def run_agent_graph(
    message: str,
    workspace_id: str,
    user_id: str,
    db: AsyncSession,
    history: Optional[List[Dict[str, Any]]] = None,
) -> AgentResult:
    result = await _GRAPH.ainvoke(
        {
            "message": message,
            "workspace_id": workspace_id,
            "user_id": user_id,
            "db": db,
            "history": history or [],
        }
    )
    return result["result"]
