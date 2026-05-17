# Phase 1: Bireysel MVP

**Süre:** 4-5 gün | **Durum:** ✅ Tamamlandı | **Bağımlılık:** Phase 0 tamamlanmış olmalı

---

## Hedef
Bireysel kategorisindeki kullanıcıların borç takibi, yatırım portföyü ve kişisel bütçe yönetimi yapabilmesi.

---

## Tamamlanan İşler

### 1A: Backend API — Dinamik Tablo Motoru ✅

**Dosya:** `backend/app/api/tables.py`

- ✅ `GET /api/tables` — Workspace tablolarını kolonlarıyla listele
- ✅ `POST /api/tables` — Yeni tablo oluştur
- ✅ `PATCH /api/tables/{id}` — Tablo meta güncelle
- ✅ `DELETE /api/tables/{id}` — Tablo sil (sistem tabloları korumalı)
- ✅ `POST /api/tables/{id}/columns` — Kolon ekle
- ✅ `PATCH /api/tables/{id}/columns/{col_id}` — Kolon güncelle
- ✅ `DELETE /api/tables/{id}/columns/{col_id}` — Kolon sil + JSONB temizle
- ✅ `GET /api/tables/{id}/rows` — Satırları listele (sayfalama, arama, sıralama)
- ✅ `POST /api/tables/{id}/rows` — Satır ekle
- ✅ `PATCH /api/tables/{id}/rows/{row_id}` — Satır güncelle (JSONB patch)
- ✅ `DELETE /api/tables/{id}/rows/{row_id}` — Soft delete

**Dosya:** `backend/app/api/dashboard.py`
- ✅ `GET /api/dashboard/bireysel` — Özet metrikler (borç, portföy, bütçe, yaklaşan ödemeler)
- ✅ `GET /api/dashboard/sirket` — Şirket özet metrikleri

### 1B: Math Tools ✅

**Dosya:** `backend/app/tools/amortization.py`
- `calculate_amortization_schedule()` — Decimal hassasiyetli amortisman tablosu
- `calculate_payoff_strategy()` — Avalanche (yüksek faiz önce) / Snowball (küçük borç önce)
- `calculate_early_payoff()` — Erken ödeme simülasyonu

**Dosya:** `backend/app/tools/portfolio_math.py`
- `calculate_portfolio_return()` — Portföy getiri analizi
- `calculate_what_if_scenario()` — What-if senaryo simülasyonu
- `calculate_maas()` — Net maaş hesabı (SGK, gelir vergisi)

**Dosya:** `backend/app/api/tools_api.py`
- `POST /api/tools/amortization`
- `POST /api/tools/payoff-strategy`
- `POST /api/tools/early-payoff`
- `POST /api/tools/portfolio-return`
- `POST /api/tools/scenario`
- `POST /api/tools/maas-hesapla`

### 1C: Frontend Sayfaları ✅

- `frontend/app/(dashboard)/bireysel/page.tsx` — Ana dashboard (metrik kartlar, Area chart, Pie chart, yaklaşan ödemeler)
- `frontend/app/(dashboard)/bireysel/borclar/page.tsx` — Kredi + kredi kartı tabloları, kayıt modal
- `frontend/app/(dashboard)/bireysel/yatirim/page.tsx` — Portföy tablosu, varlık türü filtreleri, pie chart
- `frontend/app/(dashboard)/bireysel/butce/page.tsx` — Gelir/gider listesi, bar + pie chart
- `frontend/app/(dashboard)/ayarlar/page.tsx` — Profil, workspace detayı, çıkış yap

**Kütüphaneler:** `recharts` (Area, Bar, Pie, Cell, Tooltip, Legend, ResponsiveContainer)

---

## Bu Phase'de Çözülen Kritik Bug'lar

### Bug 1: MultipleResultsFound (onboarding.py)
- **Hata:** `sqlalchemy.exc.MultipleResultsFound`
- **Neden:** `scalar_one_or_none()` birden fazla workspace bulunca exception fırlatıyor
- **Çözüm:** `.scalars().first()` ile değiştirildi
- **Dosya:** `backend/app/api/onboarding.py:221`

### Bug 2: Onboarding 404 Redirect
- **Hata:** `GET /dashboard/bireysel 404`
- **Neden:** `setup/page.tsx` yanlış path'e yönlendiriyordu
- **Çözüm:** `/dashboard/${category}` → `/${category}`
- **Dosya:** `frontend/app/onboarding/setup/page.tsx:84`

### Bug 3: load_demo_data implement edilmemişti
- **Hata:** Demo veri seçilmesine rağmen tablolar boş geliyordu
- **Neden:** `load_demo_data` flag'ı tanımlanmış ama onboarding.py'de hiç işlenmiyordu
- **Çözüm:** `onboarding.py`'ye 14 satırlık demo veri ekleme kodu yazıldı
- **Demo veriler:** 2 kredi, 2 kredi kartı, 5 portföy varlığı, 7 gelir/gider

### Bug 4: ::jsonb Syntax Error (EN KRİTİK)
- **Hata:** `asyncpg.exceptions.PostgresSyntaxError: syntax error at or near ":"`
- **Neden:** SQLAlchemy `text()` bazı named parametreleri `$N` positional'a çevirir. `::jsonb` cast içindeki `:` karakteri SQLAlchemy'ye parametre binding işareti gibi görünür.
- **Çözüm:** Tüm `::jsonb` → `cast(:param as jsonb)` ile değiştirildi
- **Etkilenen:** `onboarding.py` (options INSERT, demo rows INSERT), `tables.py` (row INSERT, row UPDATE)
- **Kural:** `text()` içinde **asla** `::type` PostgreSQL cast kullanma

### Bug 5: created_by Kolonu Yok (UndefinedColumnError)
- **Hata:** `asyncpg.exceptions.UndefinedColumnError: column "created_by" of relation "user_rows" does not exist`
- **Neden:** `user_rows` migration'da `created_by` kolonu tanımlanmamış ama INSERT SQL'inde kullanılıyordu
- **Çözüm:** INSERT kolonlarından `created_by` kaldırıldı
- **Gerçek `user_rows` kolonları:** `id, table_id, workspace_id, user_id, data, created_at, updated_at, is_deleted`

### Bug 6: CORS Görünen 500 Hatası
- **Hata:** Browser "CORS policy: No 'Access-Control-Allow-Origin' header" gösteriyordu
- **Gerçek Neden:** Backend 500 döndürünce Starlette CORS header eklemez → browser CORS hatası sanır
- **Kural:** "CORS hatası" görününce önce backend loglarına bak, 500 var mı kontrol et

---

## Kabul Kriterleri Durumu

- ✅ Demo veriler üzerinde tüm grafikler render ediliyor
- ✅ Tablo CRUD işlemleri çalışıyor
- ✅ Responsive tasarım (desktop + tablet)
- ✅ RLS her sorguda aktif
- ⬜ Sayfa yüklenme < 2 saniye (ölçülmedi)

---

## Kalan / Sonraki Phase'e Bırakılan

- ⬜ Kredi detay sayfası (amortisman tablosu görüntüleme)
- ⬜ Inline satır düzenleme
- ⬜ Math Tool birim testleri
- ⬜ Responsive: mobil görünüm
