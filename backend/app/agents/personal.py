"""Bireysel sorular icin veriye dayali (LLM'siz) yanitlar."""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Dict, List, Optional

from app.agents.types import AgentResult
from app.tools import finance_calc as calc


def personal_topic(normalized: str) -> Optional[str]:
    """Normalize edilmis (kucuk harf, Turkce karaktersiz) sorunun konusu."""

    def has(*words: str) -> bool:
        # Kelime basi eslesmesi: "nasil" icindeki "sil" sayilmaz.
        return any(re.search(rf"\b{word}", normalized) for word in words)

    if has("sil", "isaretle", "guncelle", "tavsiye", "oner"):
        return None
    if has("son odeme", "ekstre", "kesim", "yaklasan", "ne zaman", "odemem var"):
        return "upcoming"
    if has("abonelik"):
        return "subscriptions"
    if has("harcama", "harcadim", "butce", "nereye gid"):
        return "spending"
    if has("borc"):
        return None
    if has("net varlik") or (
        has("banka", "bakiye", "param", "hesab") and has("ne kadar", "toplam", "hangi", "nerede")
    ):
        return "banks"
    return None


def _money(value: float) -> str:
    formatted = f"{value:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"{formatted.removesuffix(',00')} ₺"


def answer(
    topic: str, tables: Dict[str, List[Dict[str, Any]]], budget: float, today: date
) -> AgentResult:
    if topic == "banks":
        banks = calc.bank_totals(tables.get("banka_hesaplari", []))
        if not banks["bankalar"]:
            content = "Henüz banka hesabı eklememişsin. Hesaplar & Kartlar sayfasından ekleyebilirsin."
        else:
            parts = ", ".join(f"{b['banka']}: {_money(b['bakiye'])}" for b in banks["bankalar"])
            content = f"Bankalarda toplam {_money(banks['toplam'])} var. {parts}."
        sources = ["banka_hesaplari"]
    elif topic == "spending":
        summary = calc.month_summary(
            tables.get("gelir_gider", []), today.year, today.month, today, budget
        )
        content = f"Bu ay {_money(summary['harcanan'])} harcadın."
        if summary["kalan"] is not None:
            content += f" Bütçeden kalan: {_money(summary['kalan'])}."
        if summary["kategoriler"]:
            top = ", ".join(f"{c['ad']} {_money(c['tutar'])}" for c in summary["kategoriler"][:3])
            content += f" En çok: {top}."
        sources = ["gelir_gider"]
    elif topic == "subscriptions":
        active = [s for s in tables.get("abonelikler", []) if s.get("durum", "Aktif") == "Aktif"]
        total = sum(calc.to_float(s.get("aylik_tutar")) for s in active)
        content = f"{len(active)} aktif aboneliğin var, aylık toplam {_money(total)}."
        unused = calc.unused_subscriptions(tables.get("abonelikler", []), today)
        if unused["adet"]:
            content += (
                f" İki aydır kullanmadıkların: {', '.join(unused['adlar'])}"
                f" (ayda {_money(unused['aylik_tasarruf'])})."
            )
        sources = ["abonelikler"]
    else:
        items = calc.upcoming_payments(
            tables.get("kredi_kartlari", []),
            tables.get("krediler", []),
            tables.get("abonelikler", []),
            today,
        )[:6]
        labels = {"kart": "kart ödemesi", "kesim": "hesap kesimi", "kredi": "kredi taksiti", "abonelik": "abonelik"}
        lines = [
            f"{date.fromisoformat(i['tarih']):%d.%m} {i['ad']} ({labels[i['tip']]})"
            + ("" if i["tip"] == "kesim" else f" {_money(i['tutar'])}")
            for i in items
        ]
        content = (
            "Yaklaşanlar: " + "; ".join(lines) + "."
            if lines
            else "Önümüzdeki 45 gün için kayıtlı ödeme veya kesim tarihi yok."
        )
        sources = ["kredi_kartlari", "krediler", "abonelikler"]
    return AgentResult(content=content, sources=sources, tool_name="financial_math_tool")
