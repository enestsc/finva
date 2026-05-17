# Ajan: Report Agent (Raporlayıcı Ajan)

| Alan | Değer |
|------|-------|
| **Model** | google/gemini-1.5-flash |
| **Tetikleyen** | Celery Beat (ay sonu, 1. gün 09:00) + kullanıcı manuel isteği |
| **Yetki** | Okuma + notifications tablosuna yazma |

## Celery Görevi

```python
# tasks/notifications.py

@celery.task
def monthly_summary_report():
    """Her ayın 1'inde tüm aktif workspace'ler için çalışır."""
    workspaces = get_all_active_workspaces()
    for ws in workspaces:
        summary = generate_monthly_summary(ws.id, previous_month())
        create_notification(ws.user_id, {
            "type": "monthly_summary",
            "title": f"{previous_month_name()} Aylık Finansal Özet",
            "body": summary["ozet_metin"][:200] + "...",
            "priority": "low",
            "metadata": summary
        })
```

## Rapor Bölümleri

### Bireysel Rapor Bölümleri
| Bölüm | Kaynak | Metrik |
|-------|--------|--------|
| Borç Özeti | krediler tablosu | Aylık taksit toplamı, borç azalması |
| Portföy Özeti | yatırım tabloları | Dönemsel getiri, en iyi/en kötü pozisyon |
| Bütçe Özeti | gelir_gider tablosu | Net tasarruf, kategori dağılımı |
| Önceki Ay Karşılaştırma | Tüm tablolar | Her metrikte delta (%) |
| Önümüzdeki Ay | Sistem | Yaklaşan önemli tarihler |

### Şirket Rapor Bölümleri
| Bölüm | Kaynak | Metrik |
|-------|--------|--------|
| Tahsilat Özeti | faturalar tablosu | Toplam tahsil edilen, gecikme oranı |
| Gider Özeti | sabit_giderler + personel | Kategori bazlı yük |
| Nakit Akışı | Hesaplama | Net nakit pozisyonu |
| Müşteri Riski | faturalar tablosu | En riskli 3 müşteri |
| Önceki Ay Karşılaştırma | Tüm tablolar | Büyüme/daralma trendi |

## Kullanıcı Tetiklemeli Rapor

Orchestrator şu ifadeleri tespit edince Report Agent çağrılır:
- "geçen ayın özetini ver"
- "aylık raporumu göster"
- "bu ay nasıl gitti"
- "özet rapor"

```python
async def on_demand_report(workspace_id: str, donem: str = "gecen_ay") -> str:
    """Kullanıcı istediğinde anlık rapor üretir."""
    data = await collect_period_data(workspace_id, donem)
    prompt = build_report_prompt(data, workspace_id)
    return await gemini_flash.generate(prompt)
```
