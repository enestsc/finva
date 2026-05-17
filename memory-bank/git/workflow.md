# Finva — Git Workflow ve Commit Kuralları

> Agent için: Her görev tamamlandığında bu dosyadaki kurallara göre commit at ve push yap.
> Fazı bitirdiğinde branch'i `main`'e merge et.

---

## Branch Yapısı

```
main
├── feat/phase-0-infrastructure     ← Phase 0 bitince main'e merge
├── feat/phase-1-bireysel-mvp       ← Phase 1 bitince main'e merge
├── feat/phase-2-sirket-mvp         ← Phase 2 bitince main'e merge
├── feat/phase-3-agent-intelligence ← Phase 3 bitince main'e merge
└── feat/phase-4-demo-polish        ← Phase 4 bitince main'e merge
```

### Branch Açma Komutu

```bash
# Her faza başlamadan önce main'den branch aç
git checkout main && git pull
git checkout -b feat/phase-0-infrastructure   # Phase 0 için
git checkout -b feat/phase-1-bireysel-mvp     # Phase 1 için
git checkout -b feat/phase-2-sirket-mvp       # Phase 2 için
git checkout -b feat/phase-3-agent-intelligence # Phase 3 için
git checkout -b feat/phase-4-demo-polish      # Phase 4 için
```

---

## Commit Mesajı Formatı (Conventional Commits)

```
<tip>(<kapsam>): <kısa açıklama>

[opsiyonel gövde]
```

### Tip Seçenekleri

| Tip | Ne Zaman |
|-----|---------|
| `feat` | Yeni özellik eklendi |
| `fix` | Hata düzeltildi |
| `chore` | Config, bağımlılık, build işleri |
| `refactor` | Davranış değişmeden kod yeniden yazıldı |
| `test` | Test eklendi/güncellendi |
| `docs` | Sadece dokümantasyon değişti |
| `style` | Format, boşluk (kod değişmedi) |

### Kapsam Seçenekleri

| Kapsam | Ne İçin |
|--------|---------|
| `auth` | JWT, login, register, middleware |
| `db` | Migration, şema, RLS, trigger |
| `api` | FastAPI endpoint'leri |
| `agent` | LangGraph, orchestrator, sub-agent'lar |
| `tools` | Python math araçları |
| `frontend` | Next.js sayfa ve bileşenleri |
| `dashboard` | Dashboard sayfası |
| `tables` | Dinamik tablo motoru |
| `onboarding` | Onboarding akışı |
| `notifications` | Bildirim sistemi |
| `celery` | Celery worker/beat görevleri |
| `docker` | Docker Compose, Dockerfile |
| `security` | Güvenlik katmanları |
| `deploy` | Railway, Vercel, Supabase config |

---

## Faz Bazlı Commit Örnekleri

### Phase 0 — Temel Altyapı
```bash
chore(docker): add docker-compose with postgres, redis, fastapi, nextjs
chore(docker): add backend Dockerfile with poetry
feat(db): migration 001 - create all tables
feat(db): migration 002 - enable RLS policies and triggers
feat(db): migration 003 - add performance indexes
feat(auth): JWT RS256 token creation and verification
feat(auth): register and login endpoints with HTTP-Only cookie
feat(auth): refresh token and logout endpoints
feat(auth): Google OAuth PKCE flow
feat(api): FastAPI main app with CORS and rate limit middleware
feat(api): RLS context setter dependency
feat(frontend): Next.js 14 App Router initial setup
feat(frontend): 3-panel dashboard layout (sidebar + content + chat)
feat(frontend): login and register pages with Zod validation
feat(frontend): route protection middleware
feat(onboarding): category and module selection screens
feat(onboarding): setup endpoint - create tables from templates
feat(onboarding): demo data seeding
chore(deploy): Railway backend and Vercel frontend initial deploy
```

### Phase 1 — Bireysel MVP
```bash
feat(tables): dynamic table CRUD API endpoints
feat(tables): column management endpoints
feat(tables): row CRUD with JSONB data format
feat(frontend): dynamic table grid component with column type renderers
feat(frontend): add/edit row modals
feat(dashboard): bireysel dashboard with 5 metric cards
feat(dashboard): debt trend area chart (6 months)
feat(dashboard): portfolio distribution pie chart
feat(dashboard): payment timeline component
feat(frontend): kredi (loan) list page with summary row
feat(frontend): kredi detail page with amortization table
feat(frontend): early payoff simulator modal
feat(frontend): kredi karti (credit card) page with due date alerts
feat(frontend): yatirim (investment) portfolio page with position list
feat(frontend): scenario simulator UI
feat(frontend): butce (budget) page with category donut chart
feat(tools): amortization schedule calculation (Python)
feat(tools): payoff strategy - avalanche and snowball
feat(tools): portfolio return calculation
feat(tools): scenario simulation
```

### Phase 2 — Şirket MVP
```bash
feat(dashboard): sirket dashboard with overdue alerts
feat(dashboard): cashflow bar chart (6 months)
feat(frontend): fatura (invoice) list with status filter and color coding
feat(frontend): fatura detail page
feat(frontend): nakit-akisi (cashflow) page with 30-day projection chart
feat(frontend): personel (staff) page with salary breakdown
feat(frontend): sabit-giderler (fixed expenses) page
feat(tools): cashflow projection calculation (Python)
feat(tools): maas (salary) gross-to-net calculation
fix(frontend): gecikme (overdue) day calculation using CURRENT_DATE
```

### Phase 3 — Ajan Zekası
```bash
feat(agent): LangGraph state machine with all nodes
feat(agent): WebSocket endpoint /ws/agent/{workspace_id}
feat(agent): orchestrator node with Gemini 2.0 Flash
feat(agent): SQL agent with keyword blacklist and JSONB queries
feat(tools): financial math tool dispatcher
feat(agent): portfolio analyst via OpenRouter GPT-4o-mini
feat(agent): business analyst via Gemini 1.5 Flash
feat(agent): scenario simulator agent
feat(agent): human-in-the-loop approval node
feat(agent): schema injection with Redis cache
feat(frontend): chat panel with WebSocket connection
feat(frontend): message bubble, typing indicator, tool badge
feat(frontend): approval card component with countdown
feat(frontend): suggested questions for empty state
feat(celery): daily notification check task (08:00)
feat(notifications): due date and overdue invoice alerts
test(agent): 14 core scenario tests passing
fix(agent): JSONB SQL format in orchestrator examples
```

### Phase 4 — Demo & Polish
```bash
feat(frontend): skeleton loaders for tables and charts
feat(frontend): empty state illustrations
feat(frontend): success/error toast notifications
feat(frontend): dark mode support
chore(deploy): production environment variables
fix(frontend): responsive layout for tablet breakpoints
chore(deploy): Railway + Vercel + Supabase production deploy
docs: update memory-bank progress.md - all phases complete
```

---

## Otomatik Commit Akışı (Agent İçin Talimatlar)

Agent her anlamlı iş birimini tamamladığında:

```bash
# 1. Değişiklikleri stage'e al
git add -A

# 2. Commit formatına göre mesaj yaz
git commit -m "feat(auth): JWT RS256 token creation and verification"

# 3. Remote'a push et
git push origin feat/phase-0-infrastructure

# 4. Birden fazla küçük iş varsa hepsini ayrı commit'le
git commit -m "feat(db): migration 001 - create all tables"
git commit -m "feat(db): migration 002 - enable RLS policies"
git commit -m "feat(db): migration 003 - performance indexes"
```

### Commit Sıklığı
- Her tamamlanan checklist maddesi → 1 commit
- Asla "WIP" veya "fix" gibi belirsiz mesajlar yazma
- Asla tüm bir fazı tek commit'te atma

### Faz Tamamlanınca Merge
```bash
# Phase 0 bitince:
git checkout main
git merge feat/phase-0-infrastructure --no-ff -m "feat: complete Phase 0 - infrastructure"
git push origin main
git checkout -b feat/phase-1-bireysel-mvp  # Sonraki faza geç
```

---

## .gitignore

```gitignore
# Python
__pycache__/
*.pyc
.venv/
.env
*.egg-info/

# Node
node_modules/
.next/
.env.local
.env.production

# Docker
*.log

# IDE
.vscode/
.idea/
*.swp

# OS
.DS_Store
Thumbs.db

# Secrets (asla commit'leme)
*.pem
private.key
*.p12
```

---

## GitHub Repository Yapısı

```
finva/                          ← repo root
├── CLAUDE.md                   ← Claude Code entry point
├── AGENTS.md                   ← Diğer agent'lar için
├── .gitignore
├── memory-bank/                ← Commit'lenir (proje belleği)
├── frontend/                   ← Next.js
├── backend/                    ← FastAPI
└── docker-compose.yml
```

> **NOT:** `.env` dosyası asla commit'lenmez. `.env.example` commit'lenir.
