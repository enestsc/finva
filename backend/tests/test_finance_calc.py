from datetime import date

from app.tools import finance_calc as f


def test_monthly_date_clamps_and_rolls_over():
    assert f.next_monthly_date(31, date(2027, 2, 1)) == date(2027, 2, 28)
    assert f.next_monthly_date(5, date(2026, 12, 22)) == date(2027, 1, 5)
    assert f.next_monthly_date(22, date(2026, 12, 22)) == date(2026, 12, 22)
    assert f.next_monthly_date("", date(2026, 12, 22)) is None
    assert f.next_monthly_date(40, date(2026, 12, 22)) is None


def test_month_summary_compares_same_period_and_ignores_bad_rows():
    rows = [
        {"tur": "Gider", "tarih": "2026-12-03", "tutar": 100, "kategori": "Market"},
        {"tur": "Gider", "tarih": "2026-12-10", "tutar": "50", "kategori": "Yemek"},
        {"tur": "Gider", "tarih": "2026-11-05", "tutar": 200},
        {"tur": "Gider", "tarih": "2026-11-28", "tutar": 999},  # after "today"
        {"tur": "Gelir", "tarih": "2026-12-01", "tutar": 1000},
        {"tur": "Gider", "tarih": "", "tutar": 5},
    ]
    result = f.month_summary(rows, 2026, 12, date(2026, 12, 15), 500)
    assert result["harcanan"] == 150
    assert result["kalan"] == 350
    assert result["degisim_pct"] == -25.0
    assert result["gelir"] == 1000
    assert result["seri"][-1] == {"gun": 15, "toplam": 150}
    assert [c["ad"] for c in result["kategoriler"]] == ["Market", "Yemek"]


def test_bank_totals_group_by_bank():
    result = f.bank_totals(
        [
            {"banka": "A", "bakiye": 10},
            {"banka": "B", "bakiye": 30},
            {"banka": "A ", "bakiye": "5"},
        ]
    )
    assert result["toplam"] == 45
    assert result["bankalar"][0] == {"banka": "B", "bakiye": 30}
    assert result["bankalar"][1] == {"banka": "A", "bakiye": 15}


def test_unused_subscriptions_need_two_months_and_active_state():
    today = date(2026, 12, 22)
    rows = [
        {"ad": "Eski", "aylik_tutar": 100, "son_kullanim": "2026-09-01"},
        {"ad": "Yeni", "aylik_tutar": 50, "son_kullanim": "2026-12-01"},
        {"ad": "Iptal", "aylik_tutar": 70, "son_kullanim": "2026-01-01", "durum": "İptal"},
    ]
    assert f.unused_subscriptions(rows, today) == {
        "adet": 1,
        "aylik_tasarruf": 100,
        "adlar": ["Eski"],
    }


def test_upcoming_payments_sorted_within_horizon():
    today = date(2026, 12, 22)
    items = f.upcoming_payments(
        [{"kart_adi": "K", "guncel_borc": 500, "hesap_kesim_gunu": 25, "son_odeme_gunu": 5}],
        [{"banka": "B", "aylik_taksit": 900, "odeme_gunu": 23, "durum": "Aktif"}],
        [{"ad": "S", "aylik_tutar": 10, "odeme_gunu": 1, "durum": "İptal"}],
        today,
    )
    assert [(i["tip"], i["tarih"]) for i in items] == [
        ("kredi", "2026-12-23"),
        ("kesim", "2026-12-25"),
        ("kart", "2027-01-05"),
    ]


def test_card_with_only_a_past_fixed_date_has_no_due_date():
    status = f.card_status({"son_odeme_tarihi": "2026-06-05"}, date(2026, 12, 22))
    assert status["son_odeme"] is None and status["kalan_gun"] is None
