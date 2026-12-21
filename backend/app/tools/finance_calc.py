"""Kisisel finans hesaplari. Saf fonksiyonlar: DB erisimi yok."""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

UNUSED_AFTER_DAYS = 60
# Sunucu UTC calisir; "bugun" kullanicinin saatine gore hesaplanmali (arayuz TR).
LOCAL_ZONE = ZoneInfo("Europe/Istanbul")


def local_today() -> date:
    return datetime.now(LOCAL_ZONE).date()


def to_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def to_date(value: Any) -> Optional[date]:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def day_in_month(year: int, month: int, day: int) -> date:
    """Ayin gunu; kisa aylarda son gune sabitlenir (31 -> 28/29/30)."""
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def next_monthly_date(day: Any, today: date) -> Optional[date]:
    """Verilen ayin gununun bugun veya sonrasindaki ilk tarihi."""
    number = int(to_float(day))
    if not 1 <= number <= 31:
        return None
    candidate = day_in_month(today.year, today.month, number)
    if candidate < today:
        candidate = day_in_month(*shift_month(today.year, today.month, 1), number)
    return candidate


def _expenses(rows: List[Dict[str, Any]], year: int, month: int) -> List[Dict[str, Any]]:
    result = []
    for row in rows:
        when = to_date(row.get("tarih"))
        if row.get("tur") == "Gider" and when and (when.year, when.month) == (year, month):
            result.append(row)
    return result


def month_summary(
    rows: List[Dict[str, Any]], year: int, month: int, today: date, budget: float
) -> Dict[str, Any]:
    expenses = _expenses(rows, year, month)
    spent = sum(to_float(r.get("tutar")) for r in expenses)

    last_day = calendar.monthrange(year, month)[1]
    is_current = (year, month) == (today.year, today.month)
    upto = today.day if is_current else last_day

    # Onceki ayla adil karsilastirma: icinde bulunulan ayda ayni gune kadar.
    previous = _expenses(rows, *shift_month(year, month, -1))
    previous_spent = sum(
        to_float(r.get("tutar"))
        for r in previous
        if not is_current or to_date(r.get("tarih")).day <= upto  # type: ignore[union-attr]
    )
    change = (
        round((spent - previous_spent) / previous_spent * 100, 1)
        if previous_spent > 0
        else None
    )

    daily: Dict[int, float] = {}
    categories: Dict[str, float] = {}
    for row in expenses:
        amount = to_float(row.get("tutar"))
        day = to_date(row.get("tarih")).day  # type: ignore[union-attr]
        daily[day] = daily.get(day, 0) + amount
        name = row.get("kategori") or "Diğer"
        categories[name] = categories.get(name, 0) + amount

    series, total = [], 0.0
    final_day = max([upto, *daily.keys()])
    for day in range(1, final_day + 1):
        total += daily.get(day, 0)
        series.append({"gun": day, "toplam": round(total, 2)})

    return {
        "harcanan": round(spent, 2),
        "butce": budget,
        "kalan": round(budget - spent, 2) if budget > 0 else None,
        "degisim_pct": change,
        "seri": series,
        "kategoriler": [
            {"ad": name, "tutar": round(value, 2)}
            for name, value in sorted(categories.items(), key=lambda i: -i[1])
        ],
        "gelir": round(
            sum(
                to_float(r.get("tutar"))
                for r in rows
                if r.get("tur") == "Gelir"
                and (when := to_date(r.get("tarih")))
                and (when.year, when.month) == (year, month)
            ),
            2,
        ),
    }


def unused_subscriptions(rows: List[Dict[str, Any]], today: date) -> Dict[str, Any]:
    limit = today - timedelta(days=UNUSED_AFTER_DAYS)
    unused = [
        r
        for r in rows
        if r.get("durum", "Aktif") == "Aktif"
        and (used := to_date(r.get("son_kullanim")))
        and used <= limit
    ]
    return {
        "adet": len(unused),
        "aylik_tasarruf": round(sum(to_float(r.get("aylik_tutar")) for r in unused), 2),
        "adlar": [r.get("ad", "") for r in unused],
    }


def bank_totals(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    totals: Dict[str, float] = {}
    for row in rows:
        name = str(row.get("banka") or "Diğer").strip()
        totals[name] = totals.get(name, 0) + to_float(row.get("bakiye"))
    return {
        "toplam": round(sum(totals.values()), 2),
        "bankalar": [
            {"banka": name, "bakiye": round(value, 2)}
            for name, value in sorted(totals.items(), key=lambda i: -i[1])
        ],
    }


def card_status(row: Dict[str, Any], today: date) -> Dict[str, Any]:
    statement = next_monthly_date(row.get("hesap_kesim_gunu"), today)
    due = next_monthly_date(row.get("son_odeme_gunu"), today)
    if due is None:
        # Eski kayitlar: sabit tarih. Gecmiste kaldiysa bilinmiyor sayilir.
        fixed = to_date(row.get("son_odeme_tarihi"))
        due = fixed if fixed and fixed >= today else None
    limit, debt = to_float(row.get("limit")), to_float(row.get("guncel_borc"))
    return {
        "id": row.get("id"),
        "kart_adi": row.get("kart_adi") or "Kart",
        "banka": row.get("banka") or "",
        "limit": limit,
        "borc": debt,
        "kullanilabilir": round(limit - debt, 2) if limit > 0 else None,
        "asgari": to_float(row.get("asgari_odeme")),
        "kesim_tarihi": statement.isoformat() if statement else None,
        "son_odeme": due.isoformat() if due else None,
        "kalan_gun": (due - today).days if due else None,
    }


def upcoming_payments(
    cards: List[Dict[str, Any]],
    loans: List[Dict[str, Any]],
    subscriptions: List[Dict[str, Any]],
    today: date,
    horizon_days: int = 45,
) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []

    def add(kind: str, name: str, amount: float, when: Optional[date]) -> None:
        if when and 0 <= (when - today).days <= horizon_days:
            items.append(
                {
                    "tip": kind,
                    "ad": name,
                    "tutar": amount,
                    "tarih": when.isoformat(),
                    "kalan_gun": (when - today).days,
                }
            )

    for card in cards:
        status = card_status(card, today)
        add("kesim", status["kart_adi"], status["borc"], to_date(status["kesim_tarihi"]))
        if status["borc"] > 0:
            add("kart", status["kart_adi"], status["borc"], to_date(status["son_odeme"]))
    for loan in loans:
        if loan.get("durum", "Aktif") != "Ödendi":
            add(
                "kredi",
                f"{loan.get('banka', '')} {loan.get('kredi_turu', '')}".strip() or "Kredi",
                to_float(loan.get("aylik_taksit")),
                next_monthly_date(loan.get("odeme_gunu"), today),
            )
    for sub in subscriptions:
        if sub.get("durum", "Aktif") == "Aktif":
            add(
                "abonelik",
                sub.get("ad") or "Abonelik",
                to_float(sub.get("aylik_tutar")),
                next_monthly_date(sub.get("odeme_gunu"), today),
            )
    return sorted(items, key=lambda i: (i["tarih"], i["tip"]))
