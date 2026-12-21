# Finva

**English** · [Türkçe](README.tr.md)

Finva is an agent-assisted financial workspace for individuals and small companies. Your data lives in
editable tables (debts, investments, budget, invoices, cash flow, payroll, fixed costs); dashboards
summarise it and a chat agent answers questions about it.

> **Status:** demo / MVP. The interface and the agent currently speak **Turkish only** and amounts are in TRY.
> Read [Known limitations](#known-limitations) before putting real data into it.

## Screenshots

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
docker compose exec backend alembic upgrade head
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

## Tests

With the stack running:

```bash
python3 scripts/smoke_test.py http://localhost:3000
docker compose exec backend pytest -q tests
```

It registers throw-away users, so use it on a local database only. Wait a minute between runs
(auth endpoints are rate limited).

## Known limitations

- Everything is entered by hand: there is no bank connection, adding an expense does not change an
  account balance or card debt, and recurring entries are not created automatically.
- Personal finance amounts are TRY only; investment prices are not fetched automatically.
- **PostgreSQL Row-Level Security is not effective yet.** The app connects as a database superuser,
  which bypasses every policy. Tenant isolation currently relies on the `user_id` filters in the queries.
- Rate limiting is keyed on the direct client IP; behind a proxy all users share one bucket.
- Turkish-only UI.

## Project layout

```
backend/      FastAPI app, agents, Alembic migrations
frontend/     Next.js app
scripts/      env setup and smoke test
memory-bank/  design notes and specs (Turkish)
```
