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


def due_within(day: Any, today: date, days: int = 7) -> Optional[date]:
    """Aylik odemenin onumuzdeki `days` gundeki tarihi; ay sonunu dogru atlar."""
    due = next_monthly_date(day, today)
    return due if due and (due - today).days <= days else None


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


# ─── Son odeme hatirlatmalari ────────────────────────────────────────────────
REMINDER_DAYS = {"kart": 5, "kredi": 3}
REMINDER_TITLES = {"kart": "Kart son ödemesi", "kredi": "Kredi taksiti"}


def due_reminders(cards: List[Dict[str, Any]], loans: List[Dict[str, Any]], today: date) -> List[Dict[str, str]]:
    """Bildirim gonderilecek yaklasan odemeler (kart 5, kredi 3 gun kala)."""
    reminders: List[Dict[str, str]] = []
    for item in upcoming_payments(cards, loans, [], today):
        days = item["kalan_gun"]
        if item["tip"] not in REMINDER_DAYS or days > REMINDER_DAYS[item["tip"]]:
            continue
        amount = f"{item['tutar']:,.2f}".translate(str.maketrans(",.", ".,"))
        when = "bugün" if days == 0 else f"{days} gün sonra"
        reminders.append(
            {
                "title": f"{REMINDER_TITLES[item['tip']]}: {item['ad']}",
                "body": f"₺{amount} ödemenin son günü {when}.",
                "priority": "high" if days <= 1 else "medium",
            }
        )
    return reminders


# ─── Bakiyeye isleme ─────────────────────────────────────────────────────────


def account_label(row: Dict[str, Any]) -> str:
    bank = str(row.get("banka") or "").strip()
    name = str(row.get("hesap_adi") or "").strip()
    return f"{bank} · {name}" if name else bank


def balance_effect(
    movement: Dict[str, Any],
    cards: List[Dict[str, Any]],
    accounts: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Gelir/gider kaydinin hangi karta/hesaba ne kadar islenecegini bulur.

    Yalnizca kullanici isaretlediyse (bakiyeye_isle) ve kaynak tek bir kayitla
    eslesiyorsa doner; belirsiz eslesmede hicbir bakiye degistirilmez.
    """
    if not is_true(movement.get("bakiyeye_isle")):
        return None
    source = str(movement.get("odeme_kaynagi") or "").strip().casefold()
    amount = to_float(movement.get("tutar"))
    if not source or amount <= 0:
        return None
    sign = 1 if movement.get("tur") == "Gelir" else -1

    card_matches = [c for c in cards if str(c.get("kart_adi", "")).strip().casefold() == source]
    account_matches = [a for a in accounts if account_label(a).casefold() == source] or [
        a for a in accounts if str(a.get("banka", "")).strip().casefold() == source
    ]
    if len(card_matches) == 1 and not account_matches:
        # Karttan harcama borcu artirir; karta gelir (iade) azaltir.
        return {"row": card_matches[0]["id"], "field": "guncel_borc", "delta": -sign * amount}
    if len(account_matches) == 1 and not card_matches:
        return {"row": account_matches[0]["id"], "field": "bakiye", "delta": sign * amount}
    return None


def is_true(value: Any) -> bool:
    return str(value).lower() in ("true", "1")


def money_changed(previous: Dict[str, Any], patch: Dict[str, Any]) -> bool:
    """Duzenleme bakiyeyi ilgilendiriyor mu? (Aciklama/kategori degisikligi ilgilendirmez.)"""
    normal = {
        "tutar": to_float,
        "bakiyeye_isle": is_true,
        "tur": lambda v: str(v or ""),
        "odeme_kaynagi": lambda v: str(v or ""),
    }
    return any(k in patch and fn(patch[k]) != fn(previous.get(k)) for k, fn in normal.items())


def same_target_effect(previous: Dict[str, Any], updated: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Kaynak degismediyse ayni kayda islemeye devam et; isimden yeniden eslestirme yapma.

    Hesap/kart sonradan yeniden adlandirilsa veya ayni bankada ikinci hesap acilsa
    bile tutar ilk islendigi kayitta kalir.
    """
    effect = previous.get("_islendi")
    if not effect or not is_true(updated.get("bakiyeye_isle")):
        return None
    if str(updated.get("odeme_kaynagi") or "") != str(previous.get("odeme_kaynagi") or ""):
        return None
    sign = 1 if updated.get("tur") == "Gelir" else -1
    if effect["field"] == "guncel_borc":
        sign = -sign
    return {**effect, "delta": sign * to_float(updated.get("tutar"))}


# ─── Tekrar eden kayitlar ────────────────────────────────────────────────────


def _key(name: Any) -> str:
    return str(name or "").strip().casefold()


def pending_recurring(
    movements: List[Dict[str, Any]],
    subscriptions: List[Dict[str, Any]],
    today: date,
) -> List[Dict[str, Any]]:
    """Gunu gelmis ama bu ay henuz girilmemis aylik kayitlar (oneri)."""
    this_month = (today.year, today.month)
    last_month = shift_month(today.year, today.month, -1)
    recorded: set = set()
    latest: Dict[tuple, Dict[str, Any]] = {}
    for row in sorted(movements, key=lambda r: str(r.get("tarih"))):
        when = to_date(row.get("tarih"))
        if not when:
            continue
        key = (row.get("tur"), _key(row.get("aciklama")))
        if (when.year, when.month) == this_month:
            recorded.add(key)
        elif (when.year, when.month) == last_month:
            latest[key] = row

    items: List[Dict[str, Any]] = []
    for key, row in latest.items():
        if key in recorded or row.get("tekrar") != "Aylık":
            continue
        due = day_in_month(*this_month, to_date(row["tarih"]).day)  # type: ignore[union-attr]
        if due <= today:
            items.append(
                {
                    "aciklama": row.get("aciklama"),
                    "tur": row.get("tur"),
                    "kategori": row.get("kategori"),
                    "tutar": to_float(row.get("tutar")),
                    "tarih": due.isoformat(),
                    "odeme_kaynagi": row.get("odeme_kaynagi"),
                    "bakiyeye_isle": is_true(row.get("bakiyeye_isle")),
                    "tekrar": "Aylık",
                }
            )
            recorded.add(key)
    for sub in subscriptions:
        key = ("Gider", _key(sub.get("ad")))
        number = int(to_float(sub.get("odeme_gunu")))
        if sub.get("durum", "Aktif") != "Aktif" or key in recorded or not 1 <= number <= 31:
            continue
        due = day_in_month(*this_month, number)
        if due <= today:
            items.append(
                {
                    "aciklama": sub.get("ad"),
                    "tur": "Gider",
                    "kategori": "Abonelik",
                    "tutar": to_float(sub.get("aylik_tutar")),
                    "tarih": due.isoformat(),
                    "odeme_kaynagi": None,
                    "bakiyeye_isle": False,
                    "tekrar": "Aylık",
                }
            )
            recorded.add(key)
    return sorted(items, key=lambda i: i["tarih"])


def csv_safe(value: Any) -> str:
    """Tablolama programlarinda formul calismasini engeller."""
    text = "" if value is None else str(value)
    return f"'{text}" if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text
