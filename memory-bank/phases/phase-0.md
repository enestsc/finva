# Phase 0: Temel Altyapı

**Süre:** 3-4 gün | **Durum:** 🔲 Planlandı | **Bağımlılık:** Yok — başlangıç fazı

---

## Hedef

Tüm projenin üzerine inşa edileceği temel altyapıyı kurmak. Bu faz tamamlanmadan diğer fazlara geçilmez.

---

## 0A: Docker Compose Kurulumu

> Referans: `memory-bank/docker/docker-compose.md`

### Checklist
- [ ] `docker-compose.yml` oluştur (PostgreSQL 16 + Redis 7 + FastAPI + Next.js + Adminer)
- [ ] `backend/Dockerfile` oluştur (python:3.12-slim, poetry)
- [ ] `frontend/Dockerfile.dev` oluştur (node:20-alpine)
- [ ] `backend/scripts/init.sql` oluştur (extensions + set_user_context fonksiyonu)
- [ ] `.env.example` oluştur (tüm değişkenler boş değerle)
- [ ] `docker-compose up --build` çalışıyor mu test et
- [ ] Tüm servisler healthcheck geçiyor mu kontrol et

---

## 0B: FastAPI Backend Kurulumu

> Referans: `memory-bank/techContext.md`

### Checklist
- [ ] `backend/pyproject.toml` oluştur (poetry, tüm bağımlılıklar — techContext.md'den al)
- [ ] `backend/app/main.py` — FastAPI app instance, middleware'ler, router'lar

```python
# backend/app/main.py temel yapısı:
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, tables, agent, notifications, tools, dashboard, onboarding
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware

app = FastAPI(title="Finva API", version="1.0.0")

app.add_middleware(CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(onboarding.router, prefix="/api/onboarding", tags=["onboarding"])
app.include_router(tables.router, prefix="/api/tables", tags=["tables"])
app.include_router(tools.router, prefix="/api/tools", tags=["tools"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(agent.router, prefix="/ws", tags=["agent"])

@app.get("/health")
async def health(): return {"status": "ok"}
```

- [ ] `backend/app/core/config.py` — Pydantic Settings (tüm env değişkenleri)
- [ ] `backend/app/core/database.py` — SQLAlchemy async engine + session factory
- [ ] `backend/app/middleware/rls.py` — `set_user_context()` dependency

---

## 0C: Alembic + DB Migration

> Referans: `memory-bank/database/migrations.md`

### Checklist
- [ ] `backend/alembic/` kurulumu (`alembic init alembic`)
- [ ] `alembic/env.py` — SQLAlchemy async engine ile bağlan
- [ ] Migration 001 oluştur ve çalıştır — tüm tablolar
- [ ] Migration 002 oluştur ve çalıştır — RLS + trigger'lar
- [ ] Migration 003 oluştur ve çalıştır — index'ler
- [ ] RLS izolasyon testi: 2 farklı user_id ile aynı tabloya insert et, her biri yalnızca kendi verisini görüyor mu?

```bash
docker-compose exec backend alembic upgrade head
docker-compose exec backend python scripts/test_rls.py
```

---

## 0D: JWT Auth Sistemi

> Referans: `memory-bank/security/auth-security.md`

### Checklist
- [ ] RS256 key pair oluştur (`openssl genrsa -out private.pem 2048`)
- [ ] `backend/app/security/auth.py` — `create_access_token()`, `create_refresh_token()`, `verify_token()`
- [ ] `backend/app/security/password.py` — bcrypt hash/verify + şifre güç kontrolü
- [ ] `POST /api/auth/register` endpoint
- [ ] `POST /api/auth/login` endpoint (HTTP-Only cookie set)
- [ ] `POST /api/auth/logout` endpoint (cookie clear + refresh token invalidate)
- [ ] `POST /api/auth/refresh` endpoint
- [ ] `GET /api/auth/me` endpoint
- [ ] Supabase Google OAuth kurulumu (dashboard'dan)
- [ ] `GET /api/auth/google` ve `/api/auth/google/callback` endpoint'leri

---

## 0E: Next.js Frontend Kurulumu

> Referans: `memory-bank/ui/components.md`

### Checklist
- [ ] `frontend/package.json` oluştur (tüm bağımlılıklar — techContext.md'den al)
- [ ] `npm install` çalışıyor mu
- [ ] `tailwind.config.ts` — finva renk paleti extend edilmiş
- [ ] shadcn/ui init (`npx shadcn-ui@latest init`)
- [ ] Temel shadcn bileşenler ekle: Button, Input, Dialog, Table, Badge, Progress, Sheet, Tabs, Toast
- [ ] 3 panel layout — `app/(dashboard)/layout.tsx`

```tsx
// app/(dashboard)/layout.tsx temel yapısı
export default function DashboardLayout({ children }) {
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar className="w-[280px] shrink-0" />
      <main className="flex-1 overflow-auto">{children}</main>
      <ChatPanel className="w-[380px] shrink-0" />
    </div>
  )
}
```

- [ ] `middleware.ts` — JWT kontrolü, korumasız route: `/login`, `/register`, `/onboarding/*`
- [ ] `lib/store.ts` — Zustand: user, workspace, notifications store
- [ ] `lib/api.ts` — TanStack Query client kurulumu
- [ ] `lib/socket.ts` — WebSocket singleton (ChatPanel için)

---

## 0F: Auth Sayfaları

### Checklist
- [ ] `app/(auth)/login/page.tsx` — email + şifre, "Google ile Giriş" butonu
- [ ] `app/(auth)/register/page.tsx` — email + şifre + isim, zod validasyon
- [ ] `app/onboarding/category/page.tsx` — Bireysel / Şirket seçim kartları
- [ ] `app/onboarding/bireysel/page.tsx` — modül checkbox listesi + demo data toggle
- [ ] `app/onboarding/sirket/page.tsx` — modül checkbox listesi + şirket adı input
- [ ] `app/onboarding/setup/page.tsx` — progress ekranı (adım adım ✅)
- [ ] `POST /api/onboarding/setup` backend endpoint

---

## 0G: İlk Deploy Testi

### Checklist
- [ ] Railway hesabı aç, backend service oluştur
- [ ] Railway'e Docker image push (GitHub Actions veya manuel)
- [ ] Supabase proje oluştur, connection string al
- [ ] Railway env değişkenlerini doldur
- [ ] Vercel'e frontend bağla (GitHub repo)
- [ ] Vercel env değişkenlerini doldur (`NEXT_PUBLIC_API_URL` = Railway backend URL)
- [ ] Upstash Redis oluştur, `REDIS_URL` al
- [ ] End-to-end test: register → onboarding → dashboard görünüyor mu?

---

## Kabul Kriterleri

- [ ] `docker-compose up` → tüm servisler sağlıklı başlıyor
- [ ] Kullanıcı kayıt olup giriş yapabiliyor
- [ ] Onboarding tamamlanıyor, tablolar oluşturuluyor
- [ ] Demo veriler yükleniyor
- [ ] 3 panel layout doğru render ediliyor
- [ ] RLS testi: kullanıcı A, kullanıcı B'nin verisine erişemiyor
- [ ] Railway + Vercel + Supabase canlı deploy çalışıyor
