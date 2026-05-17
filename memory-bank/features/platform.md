# Platform Geneli Özellikler

> Claude Code için: Bu dosya tüm kategorilerde ortak olan özellikleri içerir. Phase 0 ve sonrasında uygulanır.

---

## Dinamik Tablo Motoru

### API Endpoint'leri
```
GET    /api/tables                    → workspace'deki tüm tabloları listele
POST   /api/tables                    → yeni tablo oluştur
DELETE /api/tables/{table_id}         → tablo sil (soft delete değil, gerçek)
PATCH  /api/tables/{table_id}         → tablo meta güncelle (isim, renk, icon)

GET    /api/tables/{table_id}/columns → kolonları listele
POST   /api/tables/{table_id}/columns → kolon ekle
PATCH  /api/tables/{table_id}/columns/{col_id} → kolon güncelle
DELETE /api/tables/{table_id}/columns/{col_id} → kolon sil

GET    /api/tables/{table_id}/rows    → satırları listele (page, limit, filter, sort)
POST   /api/tables/{table_id}/rows    → satır ekle
PATCH  /api/tables/{table_id}/rows/{row_id} → satır güncelle (HitL gerektirir)
DELETE /api/tables/{table_id}/rows/{row_id} → satır sil (HitL gerektirir)
```

### Kolon Tipleri ve Frontend Render
| Tip | DB'de Saklama | Frontend Render |
|-----|--------------|-----------------|
| `text` | string | Düz metin input |
| `numeric` | float | Sayı input, virgülle |
| `integer` | int | Tam sayı input |
| `currency` | float | ₺ prefix, binlik ayraç: ₺12.420,50 |
| `percentage` | float | % suffix: %2.89 |
| `date` | ISO string | Türkçe tarih picker: 15 Haz 2026 |
| `datetime` | ISO string | Tarih + saat picker |
| `boolean` | bool | Toggle switch |
| `select` | string | Dropdown (options JSONB'dan) |
| `multi_select` | string[] | Multi-select chips |
| `relation` | uuid | Başka tabloya bağlı; display_name gösterilir |

### JSONB Satır Veri Formatı
```json
{
  "id": "uuid-burada",
  "table_id": "uuid-burada",
  "workspace_id": "uuid-burada",
  "user_id": "uuid-burada",
  "data": {
    "banka": "Garanti Bankası",
    "kredi_turu": "Konut",
    "anapara": 850000,
    "aylik_faiz_orani": 2.89,
    "vade_ay": 120,
    "kalan_taksit": 84,
    "aylik_taksit": 12420.50,
    "kalan_bakiye": 682000,
    "olusturma_tarihi": "2019-03-15",
    "durum": "Aktif"
  },
  "created_at": "2026-05-01T00:00:00Z",
  "updated_at": "2026-05-01T00:00:00Z"
}
```

---

## Onboarding Akışı

### Backend: POST /api/onboarding/setup
```python
class OnboardingRequest(BaseModel):
    category: Literal["bireysel", "sirket"]
    modules: List[str]  # ["borc_takibi", "yatirim", "butce"]
    load_demo_data: bool = False
    company_name: Optional[str] = None

# Bu endpoint:
# 1. workspaces kaydı oluşturur
# 2. Seçilen modüllerin tablo şablonlarını yükler (onboarding_templates tablosundan)
# 3. Her tablo için user_tables ve user_columns kayıtları oluşturur
# 4. load_demo_data=True ise demo_data.md'deki verileri user_rows'a ekler
# 5. Schema Agent'ı tetikler → Redis cache güncellenir
```

### Onboarding Şablon Anahtarları
| module key | Oluşturulan tablolar |
|-----------|---------------------|
| `borc_takibi` | krediler, kredi_kartlari, gelir_gider |
| `yatirim` | hisse_senetleri, kripto, doviz_altin, islemler |
| `butce` | gelir_gider (borc_takibi yoksa ayrı oluşturulur) |
| `faturalar` | faturalar (müşteri adı faturalar tablosunun kolonu — MVP'de ayrı tablo yok) |
| `nakit_akisi` | MVP'de ayrı tablo yok — faturalar + sabit_giderler'den Math Agent hesaplar |
| `personel` | personel (maaş bordrosu ayrı tablo değil — personel tablosundan Math Agent hesaplar) |
| `sabit_giderler` | sabit_giderler |

---

## Human-in-the-Loop (HitL) Sistemi

### WebSocket Mesaj Formatları

**Orchestrator → Frontend (onay isteği):**
```json
{
  "type": "approval_required",
  "approval_id": "uuid",
  "action": "UPDATE",
  "table_name": "Kredilerim",
  "table_display": "Kredilerim",
  "row_preview": {"banka": "Garanti Bankası", "kredi_turu": "Konut"},
  "change": {"durum": "Ödendi"},
  "explanation": "Garanti Bankası Konut kredinizi 'Ödendi' olarak işaretleyeceğim. Bu işlem geri alınamaz.",
  "expires_at": "2026-05-17T10:05:00Z"
}
```

**Frontend → Backend (kullanıcı kararı):**
```json
{
  "type": "approval_response",
  "approval_id": "uuid",
  "approved": true
}
```

**Backend → Frontend (sonuç):**
```json
{
  "type": "approval_result",
  "approval_id": "uuid",
  "approved": true,
  "message": "Garanti Bankası krediniz 'Ödendi' olarak işaretlendi."
}
```

---

## Bildirim Sistemi

### Celery Beat Görevi (Sabah 08:00)
```python
# tasks/notifications.py

@celery.task
def daily_notification_check():
    """Her sabah 08:00'de çalışır."""
    workspaces = get_all_active_workspaces()
    
    for ws in workspaces:
        # Kural 1: Yaklaşan kredi taksitleri (3 gün kala)
        check_upcoming_loan_payments(ws)
        
        # Kural 2: Kredi kartı son ödeme (5 gün kala)
        check_credit_card_due_dates(ws)
        
        # Kural 3: Gecikmiş faturalar (şirket)
        check_overdue_invoices(ws)
        
        # Kural 4: Nakit akışı riski (şirket)
        check_cashflow_risk(ws)
```

### Bildirim Öncelik Seviyeleri
| Seviye | Renk | Örnek |
|--------|------|-------|
| `critical` | 🔴 Kırmızı | Kredi kartı bugün son ödeme |
| `high` | 🟠 Turuncu | Fatura 7+ gün gecikmiş |
| `normal` | 🔵 Mavi | Taksit 3 gün sonra |
| `low` | ⚪ Gri | Aylık özet raporu |

---

## Schema Agent Tetikleyici

```python
# Tablo veya kolon her değiştiğinde çağrılır
async def trigger_schema_update(workspace_id: str):
    tables = await get_workspace_tables_with_columns(workspace_id)
    schema_text = format_schema_for_prompt(tables)
    
    # Redis'e yaz, TTL 1 saat
    await redis.setex(f"schema:{workspace_id}", 3600, schema_text)
    
    # Schema formatı (orchestrator system promptuna enjekte edilir):
    # === KULLANICININ TABLOLARI ===
    # Tablo: krediler (id: uuid)
    #   - banka [text, zorunlu, başlık]
    #   - anapara [currency]
    #   - faiz_orani [percentage]
    #   - kalan_taksit [integer]
    #   - durum [select: Aktif, Ödendi, Gecikmiş]
    # 
    # Tablo: yatirimlar (id: uuid)
    #   - sembol [text, zorunlu, başlık]
    #   - ...
```
