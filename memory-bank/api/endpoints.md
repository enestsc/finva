# Finva — Tam REST API Referansı

> Base URL (local): `http://localhost:8000`
> Base URL (prod): `https://api.finva.app`
> Tüm korumalı endpoint'ler JWT gerektirir (Authorization: Bearer {token} veya cookie)

---

## Auth Endpoint'leri (`/api/auth/`)

### POST /api/auth/register
Yeni kullanıcı kaydı.
```json
// Request
{
  "email": "ahmet@example.com",
  "password": "Güçlü123!",
  "full_name": "Ahmet Yılmaz"
}

// Response 201
{
  "id": "uuid",
  "email": "ahmet@example.com",
  "full_name": "Ahmet Yılmaz",
  "message": "Doğrulama emaili gönderildi."
}

// Error 400
{ "detail": "Bu email zaten kayıtlı." }
{ "detail": "Şifre yeterince güçlü değil." }
```

### POST /api/auth/login
```json
// Request
{ "email": "ahmet@example.com", "password": "Güçlü123!" }

// Response 200 (cookie set edilir: finva_access_token, finva_refresh_token)
{
  "user": { "id": "uuid", "email": "...", "full_name": "..." },
  "workspace": { "id": "uuid", "category": "bireysel", "active_modules": ["borc_takibi"] }
}

// Error 401
{ "detail": "Email veya şifre yanlış." }
```

### POST /api/auth/logout
```json
// Response 200
{ "message": "Oturum kapatıldı." }
```

### POST /api/auth/refresh
```json
// Response 200 (yeni access token cookie)
{ "message": "Token yenilendi." }
// Error 401: refresh token geçersiz/süresi dolmuş
```

### GET /api/auth/me ⟨protected⟩
```json
// Response 200
{
  "id": "uuid",
  "email": "ahmet@example.com",
  "full_name": "Ahmet Yılmaz",
  "plan": "free",
  "workspace": {
    "id": "uuid",
    "category": "bireysel",
    "active_modules": ["borc_takibi", "yatirim"],
    "company_name": null
  }
}
```

---

## Onboarding Endpoint'leri (`/api/onboarding/`)

### POST /api/onboarding/setup ⟨protected⟩
Kategori + modül seçimi; tabloları ve ajan izinlerini oluşturur.
```json
// Request
{
  "category": "bireysel",
  "modules": ["borc_takibi", "yatirim", "butce"],
  "load_demo_data": true,
  "company_name": null
}

// Response 201
{
  "workspace_id": "uuid",
  "tables_created": ["krediler", "kredi_kartlari", "gelir_gider", "hisse_senetleri", "kripto", "doviz_altin"],
  "demo_data_loaded": true,
  "redirect_to": "/dashboard/bireysel"
}
```

---

## Tablo Endpoint'leri (`/api/tables/`)

### GET /api/tables ⟨protected⟩
```json
// Response 200
{
  "tables": [
    {
      "id": "uuid",
      "name": "krediler",
      "display_name": "Kredilerim",
      "icon": "🏦",
      "color": "#1A56DB",
      "row_count": 3,
      "is_system": true,
      "columns": [
        { "id": "uuid", "name": "banka", "display_name": "Banka", "data_type": "text", "is_primary": true, "position": 0 },
        { "id": "uuid", "name": "anapara", "display_name": "Anapara (₺)", "data_type": "currency", "position": 1 }
      ]
    }
  ]
}
```

### POST /api/tables ⟨protected⟩
```json
// Request
{
  "name": "yeni_tablom",
  "display_name": "Yeni Tablom",
  "icon": "📋",
  "color": "#7C3AED",
  "category": "custom"
}

// Response 201
{ "id": "uuid", "name": "yeni_tablom", ... }
// Tetikler: update_schema_cache(workspace_id)
```

### PATCH /api/tables/{table_id} ⟨protected⟩
```json
// Request (sadece değiştirilen alanlar)
{ "display_name": "Yeni İsim", "icon": "🔑", "color": "#16A34A" }
// Response 200: güncel tablo objesi
```

### DELETE /api/tables/{table_id} ⟨protected⟩
```json
// Response 200
{ "message": "Tablo silindi.", "deleted_rows": 42 }
// Error 404: tablo bulunamadı
// Error 403: sistem tablosu silinemez (is_system=true)
```

---

## Kolon Endpoint'leri (`/api/tables/{table_id}/columns/`)

### POST /api/tables/{table_id}/columns ⟨protected⟩
```json
// Request
{
  "name": "erken_odeme_cezasi",
  "display_name": "Erken Ödeme Cezası (₺)",
  "data_type": "currency",
  "is_required": false,
  "default_value": "0"
}

// Response 201
{ "id": "uuid", "name": "erken_odeme_cezasi", ... }
// Tetikler: update_schema_cache(workspace_id)
```

### PATCH /api/tables/{table_id}/columns/{col_id} ⟨protected⟩
```json
// Request
{ "display_name": "Yeni Etiket", "position": 3 }
// Response 200: güncel kolon objesi
```

### DELETE /api/tables/{table_id}/columns/{col_id} ⟨protected⟩
```json
// Response 200: { "message": "Kolon silindi." }
// NOT: Bu kolon adındaki tüm satır verisi silinir (data JSONB'dan)
```

---

## Satır Endpoint'leri (`/api/tables/{table_id}/rows/`)

### GET /api/tables/{table_id}/rows ⟨protected⟩
```
Query params:
  page=1          (default: 1)
  limit=50        (default: 50, max: 200)
  sort=banka      (kolon adı)
  order=asc|desc  (default: desc)
  filter={}       (JSON: {"durum": "Aktif"})
  search=garanti  (tüm text kolonlarda arama)
```
```json
// Response 200
{
  "rows": [
    {
      "id": "uuid",
      "data": { "banka": "Garanti", "anapara": 850000, "durum": "Aktif" },
      "created_at": "2026-05-01T08:00:00Z",
      "updated_at": "2026-05-01T08:00:00Z"
    }
  ],
  "total": 3,
  "page": 1,
  "pages": 1
}
```

### POST /api/tables/{table_id}/rows ⟨protected⟩
```json
// Request
{
  "data": {
    "banka": "Halkbank",
    "kredi_turu": "İhtiyaç",
    "anapara": 120000,
    "aylik_faiz_orani": 4.50,
    "vade_ay": 36,
    "kalan_taksit": 36,
    "durum": "Aktif"
  }
}

// Response 201
{ "id": "uuid", "data": {...}, "created_at": "..." }
```

### PATCH /api/tables/{table_id}/rows/{row_id} ⟨protected⟩
> ⚠️ Bu endpoint doğrudan çağrılmaz. Ajan üzerinden HitL ile çağrılır.
```json
// Request
{ "data": { "durum": "Ödendi" } }  // sadece değişen alanlar
// Response 200: güncel row objesi
```

### DELETE /api/tables/{table_id}/rows/{row_id} ⟨protected⟩
> ⚠️ Bu endpoint doğrudan çağrılmaz. Ajan üzerinden HitL ile çağrılır.
```json
// Response 200: { "message": "Satır silindi." }
```

---

## Matematik Araçları (`/api/tools/`)

> Bu endpoint'ler ajan tarafından çağrılır. Frontend de doğrudan çağırabilir (simülatör UI için).

### POST /api/tools/amortization ⟨protected⟩
```json
// Request
{
  "anapara": 850000,
  "aylik_faiz_orani": 2.89,
  "vade_ay": 120,
  "baslangic_tarihi": "2019-03-15"
}

// Response 200
{
  "aylik_taksit": 12420.50,
  "toplam_odeme": 1490460.00,
  "toplam_faiz": 640460.00,
  "schedule": [
    { "taksit_no": 1, "tarih": "2019-04-15", "taksit_tutari": 12420.50,
      "anapara_payi": 7820.50, "faiz_payi": 4600.00, "kalan_bakiye": 842179.50 },
    // ... 120 satır
  ]
}
```

### POST /api/tools/payoff-strategy ⟨protected⟩
```json
// Request
{
  "ekstra_odeme": 20000,
  "strateji": "avalanche"  // veya "snowball"
  // krediler workspace_id'den otomatik çekilir
}

// Response 200
{
  "strateji": "avalanche",
  "aciklama": "En yüksek faiz oranlı krediyi önce kapat — maksimum faiz tasarrufu",
  "oncelik_sirasi": [
    { "banka": "Halkbank", "faiz": 4.50, "kalan_bakiye": 52000, "neden": "En yüksek faiz" },
    { "banka": "Yapı Kredi", "faiz": 3.15, "kalan_bakiye": 195000 },
    { "banka": "Garanti", "faiz": 2.89, "kalan_bakiye": 682000 }
  ],
  "normal_toplam_faiz": 687320.00,
  "strateji_toplam_faiz": 640000.00,
  "faiz_tasarrufu": 47320.00,
  "tasarruf_yuzdesi": 6.9,
  "kapanma_tarihi_fark_ay": 18
}
```

### POST /api/tools/portfolio-return ⟨protected⟩
```json
// Response 200
{
  "toplam_maliyet": 1781500,
  "toplam_deger": 2176880,
  "mutlak_getiri": 395380,
  "getiri_yuzdesi": 22.19,
  "pozisyonlar": [
    { "sembol": "THYAO", "adet": 1500, "alis_fiyati": 235.40, "guncel_fiyat": 312.80,
      "maliyet": 353100, "deger": 469200, "getiri_tl": 116100, "getiri_pct": 32.88,
      "portfoy_agirligi": 21.5 }
  ],
  "en_iyi": { "sembol": "ASELS", "getiri_pct": 42.57 },
  "en_kotu": { "sembol": "EREGL", "getiri_pct": -7.05 }
}
```

### POST /api/tools/scenario ⟨protected⟩
```json
// Request
{ "varlik_sembol": "BTC", "degisim_yuzdesi": -20.0 }

// Response 200
{
  "etkilenen_varlik": "BTC",
  "degisim_yuzdesi": -20.0,
  "mevcut_deger": 855000,
  "yeni_deger": 684000,
  "deger_farki": -171000,
  "portfoy_etkisi_pct": -7.86,
  "eski_portfoy_toplami": 2176880,
  "yeni_portfoy_toplami": 2005880
}
```

### POST /api/tools/cashflow-projection ⟨protected⟩
```json
// Request
{
  "baslangic_kasasi": 42000,
  "gun_sayisi": 30
}

// Response 200
{
  "gunluk_bakiye": [
    { "tarih": "2026-05-18", "giris": 0, "cikis": 45000, "net": -45000, "kumulatif": -3000 }
  ],
  "nakit_acigi_var_mi": true,
  "acik_gunler": ["2026-05-18"],
  "min_bakiye": { "tarih": "2026-05-18", "kumulatif": -3000 },
  "max_bakiye": { "tarih": "2026-06-10", "kumulatif": 285000 }
}
```

### POST /api/tools/maas-hesapla ⟨protected⟩
```json
// Request
{ "brut_maas": 35000 }

// Response 200
{
  "brut_maas": 35000,
  "sgk_isci": 4900,
  "issizlik_isci": 350,
  "gelir_vergisi": 2170,
  "net_maas": 27580,
  "sgk_isveren": 5425,
  "issizlik_isveren": 700,
  "toplam_isveren_maliyeti": 41125
}
```

---

## Dashboard Endpoint'leri (`/api/dashboard/`)

### GET /api/dashboard/bireysel ⟨protected⟩
```json
// Response 200 — tek istekte tüm özet veriler
{
  "toplam_borc": 929000,
  "aktif_kredi_sayisi": 3,
  "aylik_taksit_toplami": 26465.50,
  "borc_gelir_orani": 58.8,
  "portfoy_toplam_deger": 2176880,
  "portfoy_getiri_pct": 22.19,
  "net_tasarruf": 1184.50,
  "tasarruf_orani": 2.6,
  "yaklasan_odemeler": [
    { "tip": "kredi_karti", "ad": "Bonus Card", "tutar": 8920, "son_odeme": "2026-06-10", "kalan_gun": 24 }
  ],
  "borclanma_trendi": [
    { "ay": "2025-12", "toplam_borc": 1020000 },
    { "ay": "2026-01", "toplam_borc": 993500 }
  ],
  "portfoy_dagilimi": [
    { "varlik_turu": "Kripto", "toplam_deger": 1142500, "oran": 52.5 },
    { "varlik_turu": "Hisse", "toplam_deger": 660880, "oran": 30.4 }
  ]
}
```

### GET /api/dashboard/sirket ⟨protected⟩
```json
// Response 200
{
  "bekleyen_tahsilat": 363000,
  "bekleyen_fatura_sayisi": 2,
  "gecikmiş_tahsilat": 216240,
  "gecikmiş_fatura_sayisi": 2,
  "aylik_gider_toplami": 375000,
  "kasa_bakiyesi": 42000,
  "nakit_acigi_riski": true,
  "gecikme_uyarilari": [
    { "musteri": "Trendyol", "gecikme_gunu": 22, "tutar": 151200, "risk": "yuksek" }
  ],
  "aylik_cashflow": [
    { "ay": "2026-01", "tahsilat": 290000, "gider": 358000, "net": -68000 }
  ],
  "bu_hafta_odemeler": [
    { "gider_adi": "Elektrik", "tutar": 28000, "odeme_gunu": 15 }
  ]
}
```

---

## Ajan Endpoint'leri (`/api/agent/`)

### WebSocket: WS /ws/agent/{workspace_id} ⟨protected⟩

**Bağlantı:** `wss://api.finva.app/ws/agent/{workspace_id}?token={jwt}`

**Mesaj Tipleri (Client → Server):**
```json
// Kullanıcı mesajı
{ "type": "message", "content": "Toplam kredi borcum ne kadar?", "session_id": "uuid" }

// Onay kararı
{ "type": "approval_response", "approval_id": "uuid", "approved": true }

// Ping
{ "type": "ping" }
```

**Mesaj Tipleri (Server → Client):**
```json
// Ajan düşünüyor
{ "type": "thinking", "message": "Krediler tablosu sorgulanıyor..." }

// Tool kullanımı
{ "type": "tool_call", "tool": "sql_query_tool", "description": "Aktif krediler getiriliyor" }

// Metin yanıt (streaming)
{ "type": "text_chunk", "content": "Aktif kredilerinizdeki toplam..." }

// Tablo yanıt
{ "type": "table_response", "headers": [...], "rows": [...], "source": "krediler tablosu" }

// Onay isteği
{ "type": "approval_required", "approval_id": "uuid", "action": "UPDATE",
  "table_name": "Kredilerim", "change": {"durum": "Ödendi"},
  "explanation": "...", "expires_at": "..." }

// Onay sonucu
{ "type": "approval_result", "approved": true, "message": "İşlem tamamlandı." }

// Hata
{ "type": "error", "message": "Bir hata oluştu, lütfen tekrar deneyin." }

// Pong
{ "type": "pong" }
```

---

## Bildirim Endpoint'leri (`/api/notifications/`)

### GET /api/notifications ⟨protected⟩
```
Query: is_read=false, limit=20, page=1
```
```json
// Response 200
{
  "notifications": [
    {
      "id": "uuid",
      "type": "due_date",
      "title": "Kredi Taksiti Yarın",
      "body": "Garanti Bankası kredinizin ₺12.420 tutarındaki taksiti yarın.",
      "priority": "high",
      "is_read": false,
      "created_at": "2026-05-16T08:00:00Z"
    }
  ],
  "unread_count": 3
}
```

### PATCH /api/notifications/{id}/read ⟨protected⟩
```json
// Response 200: { "message": "Okundu olarak işaretlendi." }
```

### PATCH /api/notifications/read-all ⟨protected⟩
```json
// Response 200: { "message": "Tüm bildirimler okundu." }
```

---

## Hata Formatı (Standart)

```json
// Tüm hatalar bu formatta döner:
{
  "detail": "Hata mesajı burada.",
  "code": "ERROR_CODE",       // opsiyonel
  "field": "email"            // validation hatalarında hangi alan
}

// HTTP Status Kodları:
// 200 OK
// 201 Created
// 400 Bad Request (validation, iş kuralı hatası)
// 401 Unauthorized (token yok / geçersiz)
// 403 Forbidden (yetki yok)
// 404 Not Found
// 422 Unprocessable Entity (Pydantic validation)
// 429 Too Many Requests (rate limit)
// 500 Internal Server Error
```
