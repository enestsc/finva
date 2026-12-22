"""
LangGraph orchestrator for Phase 3.
"""

from __future__ import annotations

import json
import uuid
from datetime import date
from typing import Any, Dict, List, Literal, Optional, TypedDict

import google.generativeai as genai
from langgraph.graph import END, StateGraph
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.schema_cache import (
    WorkspaceContext,
    get_workspace_context_cached,
    get_workspace_schema_cached,
)
from app.agents.personal import answer as personal_answer, personal_topic
from app.agents.types import AgentResult
from app.core.config import settings
from app.core.database import set_rls_context
from app.tools.finance_calc import local_today, to_float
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


def has_any_keyword_word(message: str, keywords: List[str]) -> bool:
    """Exact whole-word match to avoid substring collisions (e.g. 'sil' inside 'karsilastir')."""
    words = set(normalize_text(message).split())
    return bool(words.intersection(keywords))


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


_CONTINUATION_WORDS = frozenset({
    "bul", "listele", "goster", "yap", "tamam", "evet", "devam",
    "hesapla", "getir", "ara", "bak", "hepsini", "hepsi", "peki", "lutfen",
})


def is_continuation_command(message: str) -> bool:
    """True when the message is a short generic command with no domain-specific content."""
    words = set(normalize_text(message).split())
    return bool(words) and len(words) <= 2 and words.issubset(_CONTINUATION_WORDS)


def infer_route_from_history(history: List[Dict[str, Any]]) -> str:
    """Look at recent assistant messages to determine the most relevant route for a follow-up command."""
    for event in reversed(history[-6:]):
        if event.get("role") != "assistant":
            continue
        sources = event.get("sources", [])
        content = normalize_text(str(event.get("content", "")))
        if "personel" in sources or "personel" in content or "calisan" in content or "maas" in content:
            return "personnel_lookup"
        if "portfoy" in sources or "portfoy" in content:
            return "portfolio_advice"
        if "faturalar" in sources and "nakit" not in content:
            return "overdue"
        if "nakit_akisi" in sources or "nakit acig" in content or "nakit akis" in content:
            return "cashflow_projection"
        if "sabit_giderler" in sources or "gider kategoris" in content:
            return "expense_breakdown"
        if "krediler" in sources or "kredi_kartlari" in sources or "toplam borc" in content:
            return "debt"
    return "fallback"


def get_effective_intent(message: str, history: Optional[List[Dict[str, Any]]]) -> str:
    """For a short follow-up command, return the last substantive user message to restore context."""
    if not is_continuation_command(message) or not history:
        return message
    for event in reversed(history[-10:]):
        if event.get("role") == "user":
            prev = str(event.get("content", ""))
            if prev and not is_continuation_command(prev) and len(prev.split()) > 2:
                return prev
    return message


def build_gemini_prompt(
    message: str,
    context: WorkspaceContext,
    schema: Dict[str, Any],
    history: Optional[List[Dict[str, Any]]] = None,
    data_context: str = "",
) -> str:
    tables = ", ".join(context.tables) if context.tables else "tablo bulunamadi"
    modules = ", ".join(context.active_modules) if context.active_modules else "modul bulunamadi"
    schema_lines = []
    for table_name, info in schema.items():
        cols = ", ".join(col["name"] for col in info.get("columns", []))
        schema_lines.append(f"- {table_name}: {cols}")
    schema_text = "\n".join(schema_lines) if schema_lines else "- tablo yok"
    history_text = ""
    if history:
        recent = history[-6:]
        lines = []
        for h in recent:
            role = "Kullanici" if h.get("role") == "user" else "Asistan"
            lines.append(f"{role}: {str(h.get('content', ''))[:200]}")
        history_text = "Onceki konusma:\n" + "\n".join(lines) + "\n\n"
    data_section = ""
    if data_context:
        data_section = f"Gercek veriler (asagidaki veriyi kullanarak dogrudan yanıtla):\n{data_context}\n\n"
    return (
        "Sen Finva'nin finansal asistanisin. Su kurallara KESINLIKLE uy:\n"
        "KURAL 1: DOGRUDAN YANIT VER. 'Bakabilirim', 'Bulabilirim', 'Kontrol edebilirim', "
        "'Tabloyu inceleyerek bulabilirim' gibi ne yapabilecegini anlatan META YORUMLAR KESINLIKLE YASAKTIR.\n"
        "KURAL 2: [Calisan Adi], [Tutar], [Deger] gibi PLACEHOLDER METIN KULLANMA. "
        "Gercek veri verilmisse onu kullan; yoksa 'veri bulunamadi' de.\n"
        "KURAL 3: Veri yoksa veya soruyu cevaplayamazsan kisa ve net soyle: 'Bu konuda yeterli veri bulunamadi.' "
        "Tahmin etme, uydurma, template yazma.\n"
        "KURAL 4: Turkce, kisa ve net yanit ver. Para: ₺ semboluyle. Yuzde: % ile.\n"
        "KURAL 5: Belirli hisse al/sat tavsiyesi verme.\n\n"
        f"Workspace: {context.category} | Moduller: {modules}\n"
        f"Tablolar: {tables}\n"
        f"Schema:\n{schema_text}\n\n"
        + data_section
        + history_text
        + f"Kullanici sorusu: {message}"
    )


async def try_gemini_fallback(
    message: str,
    context: WorkspaceContext,
    schema: Dict[str, Any],
    history: Optional[List[Dict[str, Any]]] = None,
    data_context: str = "",
) -> str | None:
    if not settings.GEMINI_API_KEY:
        return None
    genai.configure(api_key=settings.GEMINI_API_KEY)
    prompt = build_gemini_prompt(message, context, schema, history, data_context)
    model_names = ["gemini-flash-latest", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
    for model_name in model_names:
        try:
            model = genai.GenerativeModel(model_name=model_name)
            response = await model.generate_content_async(prompt, request_options={"timeout": 30})
            text_value = (response.text or "").strip()
            if text_value:
                return text_value
        except Exception:
            continue
    return None


async def build_fallback_data_context(state: OrchestratorState) -> str:
    """Fetch actual table rows for the Gemini fallback so it can answer instead of describe."""
    context = state["context"]
    workspace_id = state["workspace_id"]
    user_id = state["user_id"]
    db = state["db"]
    message = get_effective_intent(state["message"], state.get("history"))
    history = state.get("history") or []

    candidate_tables: List[str] = []
    if has_any_keyword(message, ["personel", "calisan", "calisanlar", "maas", "kadro", "unvan", "pozisyon"]):
        candidate_tables.append("personel")
    if has_any_keyword(message, ["fatura", "musteri", "tahsilat", "alacak"]):
        candidate_tables.append("faturalar")
    if has_any_keyword(message, ["gider", "masraf", "harcama", "sabit"]):
        candidate_tables.append("sabit_giderler")
    if has_any_keyword(message, ["kredi", "borc", "taksit", "banka"]):
        candidate_tables.append("krediler")
    if has_any_keyword(message, ["portfoy", "hisse", "varlik", "borsa", "yatirim"]):
        candidate_tables.append("portfoy")
    if has_any_keyword(message, ["nakit", "kasa", "akis"]):
        candidate_tables.append("nakit_akisi")

    for event in reversed(history[-4:]):
        for src in event.get("sources", []):
            if src not in candidate_tables:
                candidate_tables.append(src)

    available = set(context.tables)
    seen: dict[str, None] = {}
    for t in candidate_tables:
        seen[t] = None
    relevant = [t for t in seen if t in available][:3]

    # Genel soru ("paramı nasıl yönetirim?"): tabloların hepsinden son kayıtlar gider.
    per_table = 15
    if not relevant:
        relevant = list(context.tables)[:8]
        per_table = 10

    lines: List[str] = []
    for table_name in relevant:
        rows = await _get_table_rows_raw(workspace_id, user_id, table_name, db)
        if not rows:
            lines.append(f"\n{table_name}: kayıt yok")
            continue
        lines.append(f"\n{table_name} ({len(rows)} kayıt):")
        for row in rows[-per_table:]:
            data = {k: v for k, v in row.items() if k != "id" and v is not None}
            lines.append("  " + " | ".join(f"{k}: {v}" for k, v in list(data.items())[:8]))
    return "\n".join(lines)


async def _get_table_rows_raw(workspace_id: str, user_id: str, table_name: str, db: AsyncSession) -> List[Dict[str, Any]]:
    """Internal row fetcher used by build_fallback_data_context (avoids forward-reference issues)."""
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
            content=f"Bu işlem için onay gerekiyor. {spec['explanation']}",
            sources=[spec["table_name"]],
            tool_name="request_approval_tool",
            metadata={"approval": approval},
        )

    return AgentResult(
        content=(
            "Write isteginizi anladim ama hangi kaydi degistirecegimi netlestiremedim. "
            "Lütfen kayıt adını veya fatura numarasını daha açık yazar mısın?"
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
                "Bu şirket çalışma alanında kredi veya kredi kartı borcu kaydı görünmüyor. "
                f"Ancak aylık operasyonel yükümlülüğün yaklaşık {format_currency(operational_total)}: "
                f"net maaş ödemesi {format_currency(total_net)} ve aktif sabit giderler {format_currency(total_fixed)}. "
                f"Aktif personel sayısı {active_people}."
            ),
            sources=["personel", "sabit_giderler"],
            tool_name="sql_query_tool",
        )

    loans = await get_table_rows(workspace_id, user_id, "krediler", db)
    cards = await get_table_rows(workspace_id, user_id, "kredi_kartlari", db)
    if not loans and not cards:
        return AgentResult(
            content=(
                "Bu soruyu cevaplamak için aktif kredi veya kredi kartı verisi bulamadım. "
                "Veri geldikten sonra toplam borcunu net hesaplayabilirim."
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
            f"Aktif kredi ve kart verilerine göre toplam borcun {format_currency(total)}. "
            f"{active_loans} aktif kredi ve bakiyesi olan {card_count} kredi kartı kaydı bulundu."
        ),
        sources=["krediler", "kredi_kartlari"],
        tool_name="sql_query_tool",
    )


async def handle_portfolio_return(state: OrchestratorState) -> AgentResult:
    rows = await get_table_rows(state["workspace_id"], state["user_id"], "portfoy", state["db"])
    if not rows:
        return AgentResult(
            content="Portföy tablonuzda hesaplama yapacak aktif pozisyon bulamadım.",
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


async def handle_portfolio_advice(state: OrchestratorState) -> AgentResult:
    rows = await get_table_rows(state["workspace_id"], state["user_id"], "portfoy", state["db"])
    if not rows:
        return AgentResult(
            content="Portföy tablonuzda analiz yapacak aktif pozisyon bulamadım.",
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
    data_lines = [f"Portfoy verileri (toplam deger: {format_currency(result['toplam_deger'])}, getiri: %{result['getiri_yuzdesi']}):"]
    for pos in result.get("pozisyonlar", []):
        data_lines.append(
            f"- {pos['varlik_adi']} ({pos['varlik_turu']}): {format_currency(pos['guncel_deger'])} | getiri %{pos['getiri_yuzdesi']} | agirlik %{pos['agirlik']}"
        )
    portfolio_summary = "\n".join(data_lines)
    gemini_prompt = (
        "Asagida kullanicinin portfoy verileri bulunuyor. Kullanicinin sorusunu bu verilere dayanarak yanıtla. "
        "Turkce, net ve eyleme donusturulebilir degerl bir cevap ver. Sayisal degerlerde ₺ ve % formatini kullan. "
        "Belirli hisse al/sat tavsiyesi verme; genel degerlendirme ve portfoy cozumleri oner.\n\n"
        f"{portfolio_summary}\n\n"
        f"Kullanici sorusu: {state['message']}"
    )
    advice: Optional[str] = None
    if settings.GEMINI_API_KEY:
        genai.configure(api_key=settings.GEMINI_API_KEY)
        for model_name in ["gemini-flash-latest", "gemini-3.5-flash", "gemini-3.5-flash-lite"]:
            try:
                model = genai.GenerativeModel(model_name=model_name)
                response = await model.generate_content_async(gemini_prompt, request_options={"timeout": 30})
                text_value = (response.text or "").strip()
                if text_value:
                    advice = text_value
                    break
            except Exception:
                continue
    return AgentResult(
        content=advice or (
            f"Portfoyde {len(mapped)} pozisyon bulunuyor. Toplam getiri %{result['getiri_yuzdesi']}. "
            "Getirisi dusuk pozisyonlari detayli degerlendirmenizi onerim."
        ),
        sources=["portfoy"],
        tool_name="financial_math_tool",
    )


async def handle_expense_breakdown(state: OrchestratorState) -> AgentResult:
    workspace_id = state["workspace_id"]
    user_id = state["user_id"]
    db = state["db"]
    expenses = await get_table_rows(workspace_id, user_id, "sabit_giderler", db)
    personnel = await get_table_rows(workspace_id, user_id, "personel", db)
    invoices = await get_table_rows(workspace_id, user_id, "faturalar", db)
    categories: Dict[str, float] = {}
    fixed_total = sum(
        float(item.get("aylik_tutar", 0) or 0)
        for item in expenses
        if normalize_text(str(item.get("durum", ""))) == "aktif"
    )
    if fixed_total > 0:
        categories["Sabit Giderler"] = fixed_total
    payroll_total = 0.0
    active_count = 0
    for item in personnel:
        if normalize_text(str(item.get("durum", ""))) not in {"aktif", "izinde"}:
            continue
        salary = calculate_maas(float(item.get("brut_maas", 0) or 0))
        payroll_total += float(salary["toplam_isveren_maliyeti"])
        active_count += 1
    if payroll_total > 0:
        categories[f"Personel maaşları ({active_count} kişi)"] = payroll_total
    unpaid_total = sum(
        float(item.get("tutar", 0) or 0)
        for item in invoices
        if normalize_text(str(item.get("durum", ""))) not in {"odendi", "iptal"}
    )
    if unpaid_total > 0:
        categories["Bekleyen Faturalar"] = unpaid_total
    if not categories:
        return AgentResult(
            content="Gider kategorilerini hesaplamak için sabit gider, personel veya fatura verisi bulamadım.",
            sources=["sabit_giderler", "personel", "faturalar"],
            tool_name="sql_query_tool",
        )
    sorted_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
    grand_total = sum(categories.values())
    lines = ["Gider kategorileri buyukten kucuge:"]
    for i, (cat, amount) in enumerate(sorted_cats, 1):
        pct = (amount / grand_total * 100) if grand_total else 0
        lines.append(f"{i}. {cat}: {format_currency(amount)} (%{pct:.1f})")
    lines.append(f"\nToplam aylik yukumluluk: {format_currency(grand_total)}")
    lines.append(f"En büyük gider kategorisi: {sorted_cats[0][0]} — {format_currency(sorted_cats[0][1])}")
    return AgentResult(
        content="\n".join(lines),
        sources=["sabit_giderler", "personel", "faturalar"],
        tool_name="sql_query_tool",
    )


async def handle_personnel_lookup(state: OrchestratorState) -> AgentResult:
    personnel = await get_table_rows(state["workspace_id"], state["user_id"], "personel", state["db"])
    if not personnel:
        return AgentResult(content="Personel tablosunda kayıt bulunamadı.", sources=["personel"], tool_name="sql_query_tool")

    effective = get_effective_intent(state["message"], state.get("history"))
    want_lowest = has_any_keyword(effective, ["en dusuk", "en az", "dusuk maas", "min"])
    want_list = has_any_keyword(effective, ["listele", "tum", "hepsi", "goster", "liste", "kac kisi", "kac calisan"]) or \
        normalize_text(state["message"]) in {"listele", "goster", "liste"}

    active = [p for p in personnel if normalize_text(str(p.get("durum", ""))) not in {"ayrildi"}]
    if not active:
        active = personnel

    sorted_personnel = sorted(active, key=lambda p: float(p.get("brut_maas", 0) or 0), reverse=not want_lowest)

    if want_list:
        lines = [f"Aktif {len(active)} calisan (maasa gore sirali):"]
        for p in sorted_personnel:
            salary = calculate_maas(float(p.get("brut_maas", 0) or 0))
            pos = p.get("pozisyon") or p.get("unvan") or ""
            lines.append(
                f"- {p.get('ad_soyad', '?')}{(' (' + pos + ')') if pos else ''}: "
                f"Brut {format_currency(float(p.get('brut_maas', 0) or 0))}, "
                f"Net {format_currency(float(salary['net_maas']))}"
            )
        return AgentResult(content="\n".join(lines), sources=["personel"], tool_name="sql_query_tool")

    top = sorted_personnel[0] if sorted_personnel else None
    if not top:
        return AgentResult(content="Aktif personel kaydi bulunamadi.", sources=["personel"], tool_name="sql_query_tool")

    salary = calculate_maas(float(top.get("brut_maas", 0) or 0))
    label = "En düşük" if want_lowest else "En yüksek"
    pos = top.get("pozisyon") or top.get("unvan") or "Belirtilmemis"
    return AgentResult(
        content=(
            f"{label} maas alan calisan: {top.get('ad_soyad', 'Bilinmiyor')} ({pos}). "
            f"Brut maas: {format_currency(float(top.get('brut_maas', 0) or 0))}. "
            f"Net maas: {format_currency(float(salary['net_maas']))}."
        ),
        sources=["personel"],
        tool_name="sql_query_tool",
    )


async def handle_overdue_invoices(state: OrchestratorState) -> AgentResult:
    rows = await get_table_rows(state["workspace_id"], state["user_id"], "faturalar", state["db"])
    if not rows:
        return AgentResult(
            content="Fatura tablonuzda gecikme analizi yapacak kayıt bulamadım.",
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
        content = f"Gecikmiş faturalarınızın toplamı {format_currency(total)}. İlk kayıtlar: {'; '.join(overdue_items[:3])}."
    else:
        content = "Şu anda gecikmiş fatura görünmüyor."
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
        payroll_total += float(salary["toplam_isveren_maliyeti"])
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
        content = f"30 günlük projeksiyonda nakit açığı riski var. En düşük nokta {min_point['tarih']} tarihinde {format_currency(float(min_point['kumulatif']))}."
    else:
        content = "30 günlük projeksiyonda kritik nakit açığı görünmüyor."
    return AgentResult(content=content, sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"], tool_name="financial_math_tool")


async def handle_cashflow_advice(state: OrchestratorState) -> AgentResult:
    payload = await build_cashflow_payload(state)
    projection = payload["projection"]
    min_point = projection.get("min_bakiye") or {"tarih": date.today().isoformat(), "kumulatif": 0.0}
    top_overdues = sorted(payload["overdue_items"], key=lambda row: row["tutar"], reverse=True)[:2]
    overdue_hint = ", ".join(f"{row['musteri']} {format_currency(row['tutar'])}" for row in top_overdues) or "gecikmiş tahsilat bulunmuyor"
    content = (
        f"Nakit açığın kritik eşikte; en düşük nokta {format_short_date(str(min_point['tarih']))} tarihinde {format_currency(float(min_point['kumulatif']))}. "
        f"Bu tabloda ilk baskı maaş ödemeleri {format_currency(payload['payroll_total'])} ve aktif sabit giderler {format_currency(payload['fixed_total'])}. "
        f"Gecikmiş tahsilatların toplamı {format_currency(payload['overdue_total'])}; önce {overdue_hint} tahsilatını hızlandır. "
        "İkinci olarak 7-10 gün içinde zorunlu olmayan giderleri ertele veya parçalı öde. "
        "Üçüncü olarak maaş, SGK ve büyük gider çıkışlarını tahsilat tarihleriyle yeniden takvimle; gerekirse kısa vadeli tahsilat avansı veya limit tamponu oluştur."
    )
    return AgentResult(content=content, sources=["faturalar", "sabit_giderler", "personel", "nakit_akisi"], tool_name="business_analysis_tool")


async def handle_total_net_payroll(state: OrchestratorState) -> AgentResult:
    personnel = await get_table_rows(state["workspace_id"], state["user_id"], "personel", state["db"])
    if not personnel:
        return AgentResult(content="Personel tablosunda net ödeme hesabı yapacak aktif kayıt bulamadım.", sources=["personel"], tool_name="financial_math_tool")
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
        return AgentResult(content="Aktif personel kaydı bulunmadığı için net ödeme hesabı yapamadım.", sources=["personel"], tool_name="financial_math_tool")
    return AgentResult(
        content=f"Aktif {active_count} personel kaydına göre aylık toplam net maaş ödemeniz (yaklaşık) {format_currency(total_net)}. Toplam işveren maliyeti ise {format_currency(total_employer_cost)}.",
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
    history = state.get("history") or []

    context = state.get("context")
    personal = context is not None and context.category == "bireysel" and personal_topic(normalized)
    if is_greeting(message):
        route = "smalltalk"
    elif personal:
        route = "personal"
    elif has_any_keyword_word(message, ["isaretle", "sil", "guncelle"]) and has_any_keyword(message, ["odendi", "fatura", "gider", "personel", "kredi"]):
        route = "approval"
    elif "portfoy" in normalized and (is_advice_request(message) or has_any_keyword(message, ["hangisi", "cikarayim", "satayim", "kotu", "gelisim", "iyilestir", "onerirsin", "ne yapmali"])):
        route = "portfolio_advice"
    elif "portfoy" in normalized and "getiri" in normalized:
        route = "portfolio"
    elif "gecik" in normalized and "fatura" in normalized:
        route = "overdue"
    elif "nakit" in normalized and "akis" in normalized and is_advice_request(message):
        route = "cashflow_advice"
    elif "nakit" in normalized and "akis" in normalized:
        route = "cashflow_projection"
    elif is_advice_request(message) and history_has_cashflow_context(history):
        route = "cashflow_advice"
    elif has_any_keyword(message, ["en buyuk", "en yuksek", "karsilastir", "hangi kategori", "kategori"]) and has_any_keyword(message, ["gider", "masraf", "harcama"]):
        route = "expense_breakdown"
    elif "maas" in normalized and has_any_keyword(message, ["en yuksek", "en dusuk", "kim", "kimdir", "hangisi", "en cok", "en az"]):
        route = "personnel_lookup"
    elif has_any_keyword(message, ["personel", "calisan", "calisanlar"]) and has_any_keyword(message, ["listele", "goster", "kim", "tum", "hepsi", "hangisi", "kac kisi", "kac calisan", "bul"]):
        route = "personnel_lookup"
    elif ("net" in normalized and "odeme" in normalized) or ("maas" in normalized and has_any_keyword(message, ["toplam", "aylik", "net"])):
        route = "net_payroll"
    elif has_all_keywords(message, ["toplam", "borc"]) or has_all_keywords(message, ["borcum", "ne", "kadar"]):
        route = "debt"
    elif is_continuation_command(message):
        route = infer_route_from_history(history)
    else:
        route = "fallback"
    return {"route": route}


def next_node(state: OrchestratorState) -> str:
    route = state["route"]
    mapping = {
        "approval": "approval_node",
        "personal": "personal_node",
        "portfolio": "portfolio_node",
        "portfolio_advice": "portfolio_advice_node",
        "expense_breakdown": "expense_breakdown_node",
        "personnel_lookup": "personnel_lookup_node",
        "overdue": "overdue_node",
        "cashflow_advice": "cashflow_advice_node",
        "cashflow_projection": "cashflow_projection_node",
        "net_payroll": "net_payroll_node",
        "debt": "debt_node",
        "smalltalk": "fallback_node",
        "fallback": "fallback_node",
    }
    return mapping.get(route, "fallback_node")


async def personal_node(state: OrchestratorState) -> OrchestratorState:
    topic = personal_topic(normalize_text(state["message"]))
    names = ["banka_hesaplari", "gelir_gider", "abonelikler", "kredi_kartlari", "krediler"]
    tables = {
        name: await get_table_rows(state["workspace_id"], state["user_id"], name, state["db"])
        for name in names
    }
    budget = await state["db"].execute(
        text("SELECT settings->>'aylik_butce' FROM workspaces WHERE id = :ws AND user_id = :uid"),
        {"ws": state["workspace_id"], "uid": state["user_id"]},
    )
    return {"result": personal_answer(topic or "banks", tables, to_float(budget.scalar()), local_today())}


async def approval_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_write_intent(state)}


async def debt_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_total_debt(state)}


async def portfolio_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_portfolio_return(state)}


async def portfolio_advice_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_portfolio_advice(state)}


async def expense_breakdown_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_expense_breakdown(state)}


async def personnel_lookup_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_personnel_lookup(state)}


async def overdue_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_overdue_invoices(state)}


async def cashflow_projection_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_cashflow_projection(state)}


async def cashflow_advice_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_cashflow_advice(state)}


async def net_payroll_node(state: OrchestratorState) -> OrchestratorState:
    return {"result": await handle_total_net_payroll(state)}


async def fallback_node(state: OrchestratorState) -> OrchestratorState:
    data_context = await build_fallback_data_context(state)
    gemini_reply = await try_gemini_fallback(
        state["message"], state["context"], state["schema"], state.get("history"), data_context
    )
    return {
        "result": AgentResult(
            content=gemini_reply or (
                "Bu konuda veri bulunamadi veya yanit uretilemedi. "
                "Toplam borç, portföy getirisi, gecikmiş faturalar, nakit akışı, personel maaşları ve gider kategorilerini sorabilirsin."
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
    graph.add_node("personal_node", personal_node)
    graph.add_node("debt_node", debt_node)
    graph.add_node("portfolio_node", portfolio_node)
    graph.add_node("portfolio_advice_node", portfolio_advice_node)
    graph.add_node("expense_breakdown_node", expense_breakdown_node)
    graph.add_node("personnel_lookup_node", personnel_lookup_node)
    graph.add_node("overdue_node", overdue_node)
    graph.add_node("cashflow_projection_node", cashflow_projection_node)
    graph.add_node("cashflow_advice_node", cashflow_advice_node)
    graph.add_node("net_payroll_node", net_payroll_node)
    graph.add_node("fallback_node", fallback_node)
    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "route_intent")
    graph.add_conditional_edges("route_intent", next_node)
    graph.add_edge("approval_node", END)
    graph.add_edge("personal_node", END)
    graph.add_edge("debt_node", END)
    graph.add_edge("portfolio_node", END)
    graph.add_edge("portfolio_advice_node", END)
    graph.add_edge("expense_breakdown_node", END)
    graph.add_edge("personnel_lookup_node", END)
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
