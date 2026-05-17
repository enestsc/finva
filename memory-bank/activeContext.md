# Finva — Aktif Bağlam (Active Context)

> Bu dosya her ajan oturumunda projectbrief'ten sonra okunur. Şu an neyin yapıldığını içerir.
> **Her phase tamamlandığında bu dosya güncellenir.**

---

## Şu Anki Durum

| Alan | Değer |
|------|-------|
| **Aktif Faz** | Phase 1 — Bireysel MVP |
| **Durum** | Phase 1 büyük ölçüde tamamlandı ✅ — test edildi |
| **Son Güncelleme** | 17 Mayıs 2026 |
| **Son Commit** | `281d9a9` — fix: user_rows created_by kolonu kaldırıldı |
| **Remote** | `origin/main` 4 commit gerisinde — push gerekebilir |
| **Sonraki Adım** | Phase 2 (Şirket MVP) başlatma |

---

## Phase 1 — Tamamlanan İşler

### Backend
- ✅ `backend/app/api/tables.py` — dinamik tablo/kolon/satır tam CRUD (11 endpoint)
- ✅ `backend/app/api/dashboard.py` — bireysel + şirket özet metrikleri
- ✅ `backend/app/tools/amortization.py` — Decimal hassasiyetli amortisman, avalanche/snowball, erken ödeme
- ✅ `backend/app/tools/portfolio_math.py` — portföy getiri, what-if senaryo, maaş hesabı
- ✅ `backend/app/api/tools_api.py` — 6 math araç endpoint'i
- ✅ `backend/app/middleware/rls.py` — `set_rls_context` bağımsız async fonksiyon
- ✅ `backend/app/main.py` — Phase 1 router'ları aktif

### Frontend
- ✅ `frontend/lib/api.ts` — tablesApi, dashboardApi, toolsApi
- ✅ `frontend/app/(dashboard)/bireysel/page.tsx` — genel bakış dashboard
- ✅ `frontend/app/(dashboard)/bireysel/borclar/page.tsx` — kredi takibi
- ✅ `frontend/app/(dashboard)/bireysel/yatirim/page.tsx` — portföy
- ✅ `frontend/app/(dashboard)/bireysel/butce/page.tsx` — bütçe yönetimi
- ✅ `frontend/app/(dashboard)/ayarlar/page.tsx` — profil ve ayarlar

### Bug Fix'ler (Bu Oturumda Çözülen)
- ✅ `onboarding.py` — `scalar_one_or_none()` → `.scalars().first()` (MultipleResultsFound)
- ✅ `setup/page.tsx` — redirect `/dashboard/bireysel` → `/bireysel` (404)
- ✅ `onboarding.py` — `load_demo_data` implement edildi (14 demo satır)
- ✅ `tables.py` + `onboarding.py` — `::jsonb` cast → `cast(... as jsonb)` (syntax error)
- ✅ `tables.py` + `onboarding.py` — `created_by` kolonu INSERT'ten kaldırıldı (UndefinedColumnError)

---

## Kritik Teknik Notlar (Sonraki Agent İçin)

### DB Bağlantısı
- **Backend Supabase'e bağlanıyor** (`DATABASE_URL` → Supabase PgBouncer pool)
- Local `db` Docker container'ı boş/kullanılmıyor
- PgBouncer `transaction` pool mode → `statement_cache_size=0` zorunlu (database.py'de zaten var)

### SQLAlchemy + asyncpg Gotcha'lar
- `text()` içinde **asla** `::jsonb`, `::text` gibi PostgreSQL cast kullanma
  - ❌ `:param::jsonb` → syntax error (named param ile çakışır)
  - ✅ `cast(:param as jsonb)` → çalışır
- asyncpg JSONB kolonları **otomatik** Python `list`/`dict`'e çevirir
  - ❌ `json.loads(c[7])` → TypeError (zaten list)
  - ✅ `c[7] if isinstance(c[7], (list, dict)) else json.loads(c[7])`

### Gerçek DB Şeması (Supabase'deki)
```
user_rows:    id, table_id, workspace_id, user_id, data, created_at, updated_at, is_deleted
user_tables:  id, workspace_id, user_id, name, display_name, description, icon, color, category, is_system, row_count, created_at, updated_at
user_columns: id, table_id, workspace_id, user_id, name, display_name, data_type, is_required, is_primary, default_value, options, relation_table, position, is_hidden, format_options, created_at
workspaces:   id, user_id, name, category, active_modules, company_name, company_sector, settings, created_at, updated_at
notifications: id, user_id, workspace_id, type, title, body, priority, is_read, action_url, metadata, created_at, read_at
```

> ⚠️ **Önemli:** `user_rows`'da `created_by` kolonu **yok**. Kodu yazarken şemayla karşılaştır.

### CORS Aldatmacası
- Frontend `http://localhost:3000`, backend `http://localhost:8000`
- CORS ayarı doğru: `allow_origins=["http://localhost:3000"]`
- **Tarayıcı "CORS hatası" gösteriyorsa → asıl sorun backend 500 error'dır**
  - 500 hatalarında Starlette CORS header'ı eklemiyor → tarayıcı CORS hatası olarak gösteriyor
  - İlk kontrol: backend Docker logları

### Demo Veri (Onboarding)
- `load_demo_data=True` gönderilince onboarding.py bireysel için şunları ekler:
  - 2 kredi (Akbank Konut, Garanti Taşıt)
  - 2 kredi kartı (Axess, Bonus)
  - 5 portföy varlığı (THYAO, BIST100 ETF, Gram Altın, USD, BTC)
  - 7 gelir/gider kaydı

---

## Son Alınan Kararlar

| Karar | Gerekçe |
|-------|---------|
| 2 ana kategori: Bireysel (borç+yatırım) + Şirket | UX basitleştirildi |
| Gemini 2.0 Flash ana LLM | Türkçe, tool calling, hackathon sponsoru |
| Sub-agent'lar OpenRouter | Maliyet optimizasyonu, fallback |
| Math agent saf Python | Hallucination riski sıfır |
| JSONB satır verisi | Dinamik şema desteği |
| Railway + Supabase + Vercel + Upstash | ~₺200/ay hackathon maliyeti |
| `cast(:x as jsonb)` yerine `::jsonb` | asyncpg/SQLAlchemy uyumluluk |

---

## Sonraki Phase İçin Görevler (Phase 2)

1. `frontend/app/(dashboard)/sirket/` sayfaları
2. `backend/app/api/` şirket-spesifik endpoint'ler (fatura, nakit akışı, personel)
3. Phase 2 memory-bank dosyasını güncelle
4. `feat/phase-2-sirket-mvp` branch'i aç
