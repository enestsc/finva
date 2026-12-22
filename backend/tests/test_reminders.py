from datetime import date

from app.tools.finance_calc import due_reminders

TODAY = date(2026, 12, 22)


def test_card_within_five_days_and_loan_within_three_are_reminded() -> None:
    cards = [{"kart_adi": "Axess", "guncel_borc": 1000, "son_odeme_gunu": 27}]
    loans = [{"banka": "Akbank", "kredi_turu": "Konut", "aylik_taksit": 500, "odeme_gunu": 25}]
    titles = [r["title"] for r in due_reminders(cards, loans, TODAY)]
    assert titles == ["Kredi taksiti: Akbank Konut", "Kart son ödemesi: Axess"]


def test_due_today_is_high_priority() -> None:
    cards = [{"kart_adi": "Axess", "guncel_borc": 1000, "son_odeme_gunu": 22}]
    reminder = due_reminders(cards, [], TODAY)[0]
    assert reminder["priority"] == "high"
    assert "bugün" in reminder["body"]
    assert "₺1.000,00" in reminder["body"]


def test_far_paid_off_and_debt_free_items_are_silent() -> None:
    cards = [
        {"kart_adi": "Far", "guncel_borc": 1000, "son_odeme_gunu": 28},
        {"kart_adi": "Zero", "guncel_borc": 0, "son_odeme_gunu": 23},
    ]
    loans = [{"banka": "X", "aylik_taksit": 1, "odeme_gunu": 23, "durum": "Ödendi"}]
    assert due_reminders(cards, loans, TODAY) == []
