# AGENTS.md — Finva Projesi AI Agent Talimatları

> Bu dosya tüm AI agent'lar için evrensel giriş noktasıdır.
> Claude Code: CLAUDE.md'yi otomatik okur.
> Cursor / Windsurf: Bu dosyayı (AGENTS.md) otomatik okur.
> Diğer agent'lar (Gemini, GPT, vb.): Bu dosyayı context'e ekle veya "AGENTS.md oku" de.
>
> Her iki dosya (CLAUDE.md ve AGENTS.md) aynı içeriği taşır — hangisi okunursa aynı sonuç.

---

## Projeyi Anlamak İçin Okuma Sırası

```
1. memory-bank/projectbrief.md        ← Ne yapıyoruz, tüm dosya haritası (2 dk)
2. memory-bank/productContext.md      ← Neden yapıyoruz (2 dk)
3. memory-bank/activeContext.md       ← Şu an nerede, ne yapılıyor (1 dk)
4. memory-bank/progress.md           ← Tamamlanan / bekleyen işler (1 dk)
```

Sonra göreve göre ilgili dosyayı oku — **hepsini birden okumana gerek yok**.

---

## Proje Tek Cümlede

**Finva**: Bireysel ve Şirket kullanıcılarının finansal verilerini NocoBase mantığıyla dinamik tablolarda tuttuğu, Gemini 2.0 Flash + çok katmanlı ajan mimarisiyle doğal Türkçe sorgu, senaryo analizi ve proaktif tavsiye alabildiği, PostgreSQL Row-Level Security korumalı finansal platformdur.

---

## Görev → Hangi Dosyayı Oku

| Görev | Oku |
|-------|-----|
| Ajan kodu yazıyorum | `memory-bank/agents/orchestrator.md` + ilgili ajan dosyası |
| SQL Agent yazıyorum | `memory-bank/agents/sql-agent.md` |
| Math hesaplama | `memory-bank/agents/math-agent.md` |
| DB migration | `memory-bank/database/migrations.md` |
| DB şeması | `memory-bank/database/schema.md` |
| API endpoint | `memory-bank/api/endpoints.md` |
| Auth/güvenlik | `memory-bank/security/auth-security.md` |
| Frontend bileşeni | `memory-bank/ui/components.md` + `memory-bank/features/bireysel.md` veya `sirket.md` |
| Onboarding | `memory-bank/features/onboarding.md` |
| Docker kurulum | `memory-bank/docker/docker-compose.md` |
| Phase görevi | `memory-bank/phases/phase-X.md` |

---

## Dizin Yapısı

```
finva/
├── AGENTS.md              ← Bu dosya (Cursor, Windsurf, genel)
├── CLAUDE.md              ← Aynı içerik (Claude Code için)
├── memory-bank/           ← Tüm proje bilgisi — 34 MD dosyası
│   ├── projectbrief.md    ← ANA GİRİŞ — tam dosya haritası
│   ├── productContext.md
│   ├── activeContext.md   ← Şu anki durum
│   ├── progress.md
│   ├── techContext.md
│   ├── systemPatterns.md
│   ├── agents/            ← 10 ajan dosyası
│   ├── features/          ← 4 özellik dosyası
│   ├── database/          ← 3 DB dosyası
│   ├── api/               ← API referansı
│   ├── security/          ← Auth & güvenlik
│   ├── ui/                ← Bileşen specs
│   ├── docker/            ← Docker config
│   ├── git/
│   │   └── workflow.md
│   └── phases/            ← 5 faz
├── frontend/              ← Next.js 14 (henüz boş)
└── backend/               ← FastAPI (henüz boş)
```

---

## Kritik Kurallar (Her Zaman Uygula)

> RLS: uygulama kisitli `finva_app` rolu ile baglanir; migration'lar yetkili rolle `migrate` servisinde calisir.
> Yeni bir tablo eklersen politika + `scripts/ensure_app_role.py` yetkisi gerekir.

### Güvenlik
- Her DB sorgusunda `workspace_id` ve `user_id` filtresi ZORUNLU
- PostgreSQL RLS zaten korur ama SQL Agent'ta keyword blacklist de uygula
- WRITE işlemleri için her zaman `request_approval_tool` çağır — direkt yazma
- JWT token HTTP-Only cookie'de tutulur, localStorage'a asla yazma

### Ajan
- Finansal matematik için her zaman `tools/` klasöründeki Python fonksiyonlarını kullan
- LLM **asla** kafasından hesap yapmaz — Math Agent çağrılır
- Ajan yanıtlarında hangi tablodan veri çekildiği belirtilir
- Tablo/kolon değişiminde `update_schema_cache(workspace_id)` çağrılır

### Frontend
- Para: `₺12.420,50` (binlik nokta, ondalık virgül — `tr-TR` locale)
- Yüzde: `%2,89`
- Tarih: `15 Haz 2026` (Türkçe kısa ay)
- Negatif değerler → `text-red-600`, pozitif → `text-green-600`

### Kod Kalitesi
- TypeScript strict mode
- Python type hints zorunlu
- Async/await (callback yok)
- Pydantic v2 ile her API endpoint validate edilir

---

## Geliştirme Ortamı Kurulumu

```bash
# 1. Ortam değişkenleri
./scripts/setup-env.sh
# GEMINI_API_KEY'i .env içine yaz — memory-bank/techContext.md'e bak

# 2. Başlat
docker compose up --build

# 3. Migration'lar
docker compose run --rm migrate   # `up` zaten calistirir

# 4. Demo veri: onboarding ekranında demo veri seçeneğini işaretle

# Erişim:
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000
# API Docs: http://localhost:8000/docs
# Adminer:  http://localhost:8001
```

---

## Sık Karşılaşılan Sorunlar

| Sorun | Çözüm |
|-------|-------|
| `permission denied for table` | `set_user_context(user_id)` her DB session'da çalışıyor mu? |
| Ajan yeni tabloyu tanımıyor | `update_schema_cache(workspace_id)` çağrıldı mı? Redis ayakta mı? |
| WebSocket kopuyor | Frontend'de reconnect logic var mı? `onclose` → 5sn sonra retry |
| Math hesabı yanlış | `Decimal` kullanıldığından emin ol, `float` değil |
| CORS hatası | FastAPI CORS middleware'de `localhost:3000` var mı? |
| HitL çalışmıyor | LangGraph `interrupt_before=["human_approval"]` set edilmiş mi? |

---

## Git Workflow (Her Commit Öncesi)

> Detay için: `memory-bank/git/workflow.md`

**Branch → Faz eşleşmesi:**
- `feat/phase-0-infrastructure` → Phase 0
- `feat/phase-1-bireysel-mvp` → Phase 1
- `feat/phase-2-sirket-mvp` → Phase 2
- `feat/phase-3-agent-intelligence` → Phase 3
- `feat/phase-4-demo-polish` → Phase 4

Her tamamlanan checklist maddesi = 1 commit. Faz bitince `main`'e merge.
