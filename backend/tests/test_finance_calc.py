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


CARDS = [{"id": "c1", "kart_adi": "Bonus"}]
ACCOUNTS = [
    {"id": "a1", "banka": "Akbank", "hesap_adi": "Maaş"},
    {"id": "a2", "banka": "Akbank", "hesap_adi": "Birikim"},
    {"id": "a3", "banka": "Ziraat"},
]


def movement(source, tur="Gider", flag=True, amount=100):
    return {"odeme_kaynagi": source, "tur": tur, "tutar": amount, "bakiyeye_isle": flag}


def test_balance_effect_directions():
    assert f.balance_effect(movement("bonus"), CARDS, ACCOUNTS) == {"row": "c1", "field": "guncel_borc", "delta": 100}
    assert f.balance_effect(movement("Ziraat"), CARDS, ACCOUNTS)["delta"] == -100
    assert f.balance_effect(movement("Ziraat", "Gelir"), CARDS, ACCOUNTS)["delta"] == 100
    assert f.balance_effect(movement("Akbank · Maaş"), CARDS, ACCOUNTS)["row"] == "a1"


def test_balance_is_untouched_when_unrequested_or_ambiguous():
    assert f.balance_effect(movement("Ziraat", flag=False), CARDS, ACCOUNTS) is None
    assert f.balance_effect(movement("Akbank"), CARDS, ACCOUNTS) is None
    assert f.balance_effect(movement("Nakit"), CARDS, ACCOUNTS) is None


def test_pending_recurring_only_due_and_missing_entries():
    today = date(2026, 12, 10)
    rows = [
        {"tur": "Gider", "aciklama": "Kira", "tarih": "2026-11-01", "tutar": 100, "tekrar": "Aylık"},
        {"tur": "Gelir", "aciklama": "Maaş", "tarih": "2026-11-05", "tutar": 900, "tekrar": "Aylık"},
        {"tur": "Gelir", "aciklama": "maaş", "tarih": "2026-12-05", "tutar": 900},
        {"tur": "Gider", "aciklama": "Geç", "tarih": "2026-11-25", "tutar": 1, "tekrar": "Aylık"},
    ]
    subs = [{"ad": "Netflix", "aylik_tutar": 50, "odeme_gunu": 8}, {"ad": "Kira", "aylik_tutar": 1, "odeme_gunu": 1}]
    assert [(i["aciklama"], i["tarih"]) for i in f.pending_recurring(rows, subs, today)] == [
        ("Kira", "2026-12-01"),
        ("Netflix", "2026-12-08"),
    ]


def test_csv_cells_cannot_start_a_formula():
    assert f.csv_safe("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert f.csv_safe("Market") == "Market"


def test_personal_questions_are_answered_from_data():
    from app.agents import personal

    assert personal.personal_topic("hangi bankada ne kadar param var") == "banks"
    assert personal.personal_topic("bu ay ne kadar harcadim") == "spending"
    assert personal.personal_topic("kartimin son odeme tarihi ne zaman") == "upcoming"
    assert personal.personal_topic("toplam borcum ne kadar") is None
    result = personal.answer("banks", {"banka_hesaplari": [{"banka": "A", "bakiye": 1250.5}]}, 0, date(2026, 12, 22))
    assert "1.250,50 ₺" in result.content


def test_description_edit_does_not_touch_balances():
    previous = movement("Ziraat")
    assert not f.money_changed(previous, {"aciklama": "x", "tutar": "100", "bakiyeye_isle": "true"})
    assert f.money_changed(previous, {"tutar": 120})


def test_amount_edit_stays_on_the_originally_posted_record():
    previous = {**movement("Akbank"), "_islendi": {"row": "a1", "field": "bakiye", "delta": -100}}
    assert f.same_target_effect(previous, {**previous, "tutar": 40}) == {"row": "a1", "field": "bakiye", "delta": -40}
    assert f.same_target_effect(previous, {**previous, "odeme_kaynagi": "Ziraat"}) is None


def test_recurring_keeps_the_opt_out():
    rows = [{"tur": "Gider", "aciklama": "Kira", "tarih": "2026-11-01", "tutar": 1, "tekrar": "Aylık",
             "odeme_kaynagi": "Ziraat", "bakiyeye_isle": False}]
    assert f.pending_recurring(rows, [], date(2026, 12, 10))[0]["bakiyeye_isle"] is False


def test_question_matching_uses_word_starts():
    from app.agents import personal

    assert personal.personal_topic("bu ay harcamam nasil") == "spending"
    assert personal.personal_topic("bankalara ne kadar borcum var") is None
