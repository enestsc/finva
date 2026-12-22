# Finva

**English** · [Türkçe](README.tr.md)

Finva is an agent-assisted financial workspace for individuals and small companies. Your data lives in
editable tables (debts, investments, budget, invoices, cash flow, payroll, fixed costs); dashboards
summarise it and a chat agent answers questions about it.

> **Status:** demo / MVP. The interface and the agent currently speak **Turkish only** and amounts are in TRY.
> Read [Known limitations](#known-limitations) before putting real data into it.

## Screenshots

![Landing page](docs/screenshots/landing.png)

| Expense tracker | Accounts & cards |
|---|---|
| ![Expense tracker](docs/screenshots/harcama-takibi.png) | ![Accounts and cards](docs/screenshots/hesaplar.png) |

| Personal dashboard | Company dashboard |
|---|---|
| ![Personal dashboard](docs/screenshots/bireysel.png) | ![Company dashboard](docs/screenshots/sirket.png) |
| **Debts** | **Cash-flow projection** |
| ![Debt tracking](docs/screenshots/bireysel-borclar.png) | ![Cash flow](docs/screenshots/sirket-nakit-akisi.png) |
| **Portfolio** | **Invoices** |
| ![Portfolio](docs/screenshots/bireysel-yatirim.png) | ![Invoices](docs/screenshots/sirket-faturalar.png) |

All screenshots show built-in demo data.

## Features

- **Expense tracker:** monthly budget, spent / remaining, change vs. last month, categories, and a
  warning for subscriptions unused for two months
- **Accounts & cards:** balance per bank, net worth, card statement and due dates, and a 45-day list
  of upcoming card, loan and subscription payments
- Optionally post a movement to a bank balance or card debt; pay a card from an account
- One-click suggestions for monthly entries, and CSV export
- In-app reminders 5 days before a card due date and 3 days before a loan instalment
- Public landing page; change password, download all your data, or delete the account
- Portfolio prices are entered by hand, updated in one dialog and flagged when older than 7 days
- Balance, spending, subscription and due-date questions are answered without an AI key
- Personal and company workspaces with selectable modules
- User-defined tables and columns
- Loan amortisation, payoff strategy, portfolio return, salary and cash-flow calculators
- Chat agent over WebSocket (LangGraph). Common questions are answered by deterministic Python
  tools; open-ended ones use Gemini when an API key is set
- Approval step for agent-proposed changes, plus daily risk notifications

## Stack

Next.js 14 · FastAPI · PostgreSQL 16 · Redis 7 · Celery · LangGraph · Docker Compose

## Quick start

Requirements: Docker with Compose, `openssl`, `python3`.

```bash
git clone https://github.com/enestsc/finva.git
cd finva
./scripts/setup-env.sh
docker compose up -d --build
```

Open <http://localhost:3000>, register, pick a workspace type and tick the demo-data option.

| Service | URL |
|---|---|
| Web app | <http://localhost:3000> |
| API docs | <http://localhost:8000/docs> |
| Adminer (DB UI) | <http://localhost:8001> |

If a port is taken, change `DB_PORT`, `REDIS_PORT` or `ADMINER_PORT` in `.env`.

### AI key (optional)

Set `GEMINI_API_KEY` in `.env`, then run `docker compose up -d` again.

## Your data

Everything is stored in the `postgres_data` Docker volume on your machine. `docker compose down` keeps it;
**`docker compose down -v` deletes it**.

```bash
# backup
docker compose exec -T db pg_dump -U finva --clean --if-exists finva_db > backup.sql
# restore
docker compose exec -T db psql -U finva -d finva_db < backup.sql
```

## Security and deployment

The app connects as the restricted `finva_app` role, so PostgreSQL Row-Level Security separates users
even if a query forgets its `user_id` filter. In Compose the `migrate` service runs migrations and
prepares that role on every `up`. Elsewhere, run the migrations **before** starting a new backend
version (without migration 005 every sign-in fails):

1. `alembic upgrade head` with `DATABASE_DIRECT_URL` (owner role)
2. `APP_DB_PASSWORD=<strong password> python scripts/ensure_app_role.py`
3. Point `DATABASE_URL` at `finva_app`
4. Behind a reverse proxy, set `TRUSTED_PROXY_HOPS`

Compose ports listen on `127.0.0.1` only and use development passwords.

### Free hosting (Vercel + Render + Supabase)

1. **Supabase:** create a project with the Data API turned off; copy the *Session pooler* connection string.
2. **Render:** New > Blueprint > this repository (`render.yaml`). Paste that string (with the database
   password in it) as `DATABASE_DIRECT_URL` and an RS256 private key as `JWT_SECRET_KEY`.
   Migrations and the restricted role are set up on start. Add `GEMINI_API_KEY` later if you want free-form questions.
3. **Vercel:** set `BACKEND_URL=https://<service>.onrender.com` and
   `NEXT_PUBLIC_WS_URL=wss://<service>.onrender.com`, then redeploy.

The free service sleeps after 15 idle minutes (the first request then takes about a minute), and Supabase
pauses free projects after a week of little use.

## Tests

With the stack running:

```bash
python3 scripts/smoke_test.py http://localhost:3000
docker compose exec backend pytest -q tests
docker compose exec backend python scripts/test_rls.py   # after the smoke test
```

It registers throw-away users, so use it on a local database only. Wait a minute between runs
(auth endpoints are rate limited).

## Known limitations

- Everything is entered by hand: there is no bank connection; monthly entries are suggested, never
  added without you.
- Personal finance amounts are TRY only; investment prices are not fetched automatically.
- The UI is Turkish only.
- No password reset: that needs an email provider.
- Salary figures are rough estimates (hard-coded tax assumptions), not a payroll calculation.
- The privacy page is a draft; add your legal details and have it reviewed before going live.

## Project layout

```
backend/      FastAPI app, agents, Alembic migrations
frontend/     Next.js app
scripts/      env setup and smoke test
memory-bank/  design notes and specs (Turkish)
```
