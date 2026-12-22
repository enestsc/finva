from datetime import date

from app.tools.finance_calc import due_within


def test_wraps_into_next_month() -> None:
    assert due_within(3, date(2026, 12, 28)) == date(2027, 1, 3)
    assert due_within(10, date(2026, 12, 28)) is None


def test_short_month_clamps_late_days() -> None:
    assert due_within(31, date(2027, 2, 28)) == date(2027, 2, 28)
    assert due_within(1, date(2027, 2, 28)) == date(2027, 3, 1)


def test_mid_month() -> None:
    assert due_within(22, date(2026, 12, 15)) == date(2026, 12, 22)
    assert due_within(23, date(2026, 12, 15)) is None
    assert due_within("", date(2026, 12, 15)) is None
