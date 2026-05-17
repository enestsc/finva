# Ajan: Notification Agent (Proaktif Bildirim)

| Alan | Değer |
|------|-------|
| **Tip** | Celery Beat zamanlanmış görev |
| **Çalışma Zamanı** | Her sabah 08:00 (Türkiye saati) |
| **Model** | Gemini 1.5 Flash (bildirim metni için) |
| **Yetki** | Okuma + Bildirim yazma (notifications tablosuna INSERT) |

## Celery Beat Konfigürasyonu
```python
# celery_config.py
CELERYBEAT_SCHEDULE = {
    "daily-notification-check": {
        "task": "tasks.notifications.daily_check",
        "schedule": crontab(hour=8, minute=0),  # Her gün 08:00
        "options": {"timezone": "Europe/Istanbul"}
    }
}
```

## Kontrol Kuralları

```python
# tasks/notifications.py

async def daily_check():
    workspaces = await get_all_active_workspaces()
    
    for ws in workspaces:
        await check_loan_payments(ws)        # Kural 1
        await check_credit_cards(ws)         # Kural 2
        await check_overdue_invoices(ws)     # Kural 3 (şirket)
        await check_cashflow_risk(ws)        # Kural 4 (şirket)

# KURAL 1: Kredi taksiti yaklaşıyor
async def check_loan_payments(ws):
    krediler = await sql("SELECT * FROM user_rows WHERE table_id=krediler AND durum=Aktif")
    for kredi in krediler:
        odeme_gunu = kredi["data"]["odeme_gunu"]  # ayın kaçında
        bugun = date.today().day
        kalan_gun = odeme_gunu - bugun
        
        if kalan_gun in [3, 1, 0]:
            await create_notification(ws.user_id, {
                "type": "due_date",
                "title": f"Kredi Taksiti {'Bugün' if kalan_gun==0 else f'{kalan_gun} Gün Sonra'}",
                "body": f"{kredi['data']['banka']} {kredi['data']['kredi_turu']} kredinizin "
                        f"₺{kredi['data']['aylik_taksit']:,.0f} tutarındaki taksiti "
                        f"{'bugün' if kalan_gun==0 else f'{kalan_gun} gün sonra'} ödeme günü.",
                "priority": "critical" if kalan_gun == 0 else "high" if kalan_gun == 1 else "normal"
            })

# KURAL 3: Gecikmiş fatura uyarısı
async def check_overdue_invoices(ws):
    if "faturalar" not in ws.active_modules:
        return
    faturalar = await sql(
        f"SELECT data, id FROM user_rows "
        f"WHERE table_id='{faturalar_table_id}' AND workspace_id='{ws.id}' "
        f"AND (data->>'durum')='Bekliyor' "
        f"AND (data->>'vade_tarihi')::date < CURRENT_DATE"
    )
    for f in faturalar:
        gecikme = (date.today() - date.fromisoformat(f["data"]["vade_tarihi"])).days
        if gecikme in [1, 7, 14, 30]:
            await create_notification(ws.user_id, {
                "type": "overdue_invoice",
                "title": f"Gecikmiş Fatura — {gecikme} Gün",
                "body": f"{f['data']['musteri']} müşterisinin ₺{f['data']['toplam']:,.0f} tutarlı "
                        f"faturası {gecikme} gündür gecikiyor.",
                "priority": "critical" if gecikme >= 14 else "high"
            })
```
