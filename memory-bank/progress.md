# Finva — İlerleme Takibi

> Her phase tamamlandığında güncelle. ✅ = tamamlandı | 🔄 = devam ediyor | 🔲 = planlandı

---

## Faz Durumu

| Faz | Açıklama | Durum |
|-----|----------|-------|
| Phase 0 | Temel Altyapı (Docker, DB, Auth, Onboarding) | ✅ Tamamlandı |
| Phase 1 | Bireysel MVP (tablolar, dashboard, grafikler) | 🔄 Devam Ediyor |
| Phase 2 | Şirket MVP (fatura, nakit akışı, personel) | 🔲 Planlandı |
| Phase 3 | Ajan Zekası (WebSocket, LangGraph, tüm ajanlar) | 🔲 Planlandı |
| Phase 4 | Demo & Polish (senaryo, UI, deploy, jüri hazırlığı) | 🔲 Planlandı |

---

## Tamamlanan ✅

### Phase 0 — Temel Altyapı (Mayıs 2026)
- [x] feat/phase-0-infrastructure branch açıldı
- [x] docker-compose.yml (PostgreSQL 16, Redis 7, FastAPI, Next.js, Adminer, Celery)
- [x] backend/Dockerfile (python:3.12-slim, poetry)
- [x] frontend/Dockerfile.dev (node:20-alpine)
- [x] backend/scripts/init.sql (uuid-ossp, pgcrypto, set_user_context)
- [x] .env.example (tüm değişkenler belgelenmiş)
- [x] .gitignore (Python, Node, secrets)
- [x] FastAPI main.py (CORS, rate limit, security headers middleware)
- [x] Pydantic Settings (config.py)
- [x] SQLAlchemy async engine (database.py)
- [x] RLS middleware dependency
- [x] Rate limit middleware (Redis tabanlı)
- [x] Alembic kurulumu + env.py
- [x] Migration 001 — tüm tablolar (users, workspaces, user_tables, user_columns, user_rows, agent_logs, approval_requests, notifications, onboarding_templates)
- [x] Migration 002 — RLS politikaları + trigger'lar
- [x] Migration 003 — GIN index + performans index'leri
- [x] RLS test scripti (scripts/test_rls.py)
- [x] JWT RS256 auth (create_access_token, create_refresh_token, verify_token)
- [x] bcrypt password hash/verify + güç kontrolü
- [x] User + Workspace SQLAlchemy modelleri
- [x] Auth API (register, login, logout, refresh, me)
- [x] Onboarding API (setup endpoint — workspace + tablo + kolon + bildirim)
- [x] Next.js 14 App Router kurulumu
- [x] Tailwind config (Finva renk paleti, dark mode)
- [x] 3-panel dashboard layout (Sidebar + main + ChatPanel)
- [x] Zustand stores (AuthStore + NotificationStore)
- [x] TanStack Query client + providers
- [x] WebSocket singleton (auto-reconnect 5sn)
- [x] Route protection middleware
- [x] Login sayfası (email+şifre, Zod, Google OAuth butonu)
- [x] Register sayfası (şifre güç göstergesi, Zod)
- [x] Onboarding: kategori seçimi
- [x] Onboarding: bireysel modül seçimi
- [x] Onboarding: şirket modül seçimi
- [x] Onboarding: setup progress sayfası
- [x] GitHub Actions CI/CD
- [x] Railway + Vercel deploy config

### Dokümantasyon (Mayıs 2026)
- [x] PRD v3.0 (Finva_PRD_v3.0_Tam.docx) — 1875 paragraf, 15 bölüm
- [x] CLAUDE.md — Claude Code giriş noktası
- [x] Memory Bank tam kurulumu (32 MD dosyası)
  - projectbrief.md, productContext.md, activeContext.md, progress.md
  - techContext.md, systemPatterns.md
  - agents/: orchestrator, sql-agent, math-agent, debt-optimizer,
    portfolio-analyst, business-analyst, scenario-simulator,
    notification-agent, report-agent, schema-agent
  - features/: platform, bireysel, sirket, onboarding
  - database/: schema, migrations, demo-data
  - api/: endpoints
  - security/: auth-security
  - ui/: user-flows, components
  - docker/: docker-compose
  - phases/: phase-0 through phase-4

---

## Devam Eden 🔄

### Phase 1 — Bireysel MVP (Mayıs 2026)
- [x] **Bug Fix:** onboarding.py scalar_one_or_none → .scalars().first()
- [x] **Bug Fix:** setup/page.tsx redirect /dashboard/bireysel → /bireysel
- [x] backend/app/api/tables.py (tablo/kolon/satır tam CRUD)
- [x] backend/app/api/dashboard.py (bireysel + şirket özet)
- [x] backend/app/tools/amortization.py (amortisman, avalanche/snowball, erken ödeme)
- [x] backend/app/tools/portfolio_math.py (portföy getiri, senaryo, maaş hesabı)
- [x] backend/app/api/tools_api.py (math endpoint'leri)
- [x] backend/app/main.py güncellendi (Phase 1 router'ları)
- [x] frontend/lib/api.ts genişletildi (tablesApi, dashboardApi, toolsApi)
- [x] frontend/app/(dashboard)/bireysel/page.tsx (genel bakış dashboard)
- [x] frontend/app/(dashboard)/bireysel/borclar/page.tsx (kredi + kredi kartı tabloları)
- [x] frontend/app/(dashboard)/bireysel/yatirim/page.tsx (portföy tablosu + pie chart)
- [x] frontend/app/(dashboard)/bireysel/butce/page.tsx (gelir-gider + grafik)
- [x] frontend/app/(dashboard)/ayarlar/page.tsx (profil + ayarlar)
- [ ] Math Tool birim testleri
- [ ] Demo veri yükleme scripti

---

## Bilinen Riskler

| Risk | Etki | Önlem |
|------|------|-------|
| Gemini API rate limit | Demo yavaşlaması | Redis cache + Gemini Flash fallback |
| JSONB sorgu performansı | Büyük veri setleri | GIN index + LIMIT |
| WebSocket bağlantı kopması | Kötü UX | Exponential backoff reconnect |
| Math hallucination | Yanlış hesap | Saf Python araçlar, unit test |
| Demo günü teknik sorun | Kötü jüri izlenimi | Phase 4'te tam senaryo pratiği |

---

## Performans Hedefleri

| Metrik | Hedef |
|--------|-------|
| İlk token gecikmesi | < 800ms |
| Sayfa yüklenme | < 2.5s |
| DB sorgu süresi | < 150ms |
| Lighthouse skoru | ≥ 85 |
| Math doğruluk | %100 (unit test ile) |
| Çapraz kullanıcı erişimi | 0 |
