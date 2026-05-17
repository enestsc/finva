# Docker Compose Yapılandırması

> Bu dosya LOCAL GELİŞTİRME içindir. Production'da her servis ayrı platformda çalışır.

---

## docker-compose.yml

```yaml
version: '3.9'

services:
  # ─── PostgreSQL ───────────────────────────────────
  db:
    image: postgres:16-alpine
    container_name: finva_db
    restart: unless-stopped
    environment:
      POSTGRES_DB: finva_db
      POSTGRES_USER: finva
      POSTGRES_PASSWORD: finva_dev_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend/scripts/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U finva -d finva_db"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ─── Redis ───────────────────────────────────────
  redis:
    image: redis:7-alpine
    container_name: finva_redis
    restart: unless-stopped
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

  # ─── FastAPI Backend ──────────────────────────────
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: finva_backend
    restart: unless-stopped
    environment:
      DATABASE_URL: postgresql+asyncpg://finva:finva_dev_password@db:5432/finva_db
      REDIS_URL: redis://redis:6379
      JWT_SECRET_KEY: ${JWT_SECRET_KEY}
      JWT_PUBLIC_KEY: ${JWT_PUBLIC_KEY}
      GEMINI_API_KEY: ${GEMINI_API_KEY}
      OPENROUTER_API_KEY: ${OPENROUTER_API_KEY}
      OLLAMA_BASE_URL: ${OLLAMA_BASE_URL:-http://host.docker.internal:11434}
      SUPABASE_URL: ${SUPABASE_URL}
      SUPABASE_ANON_KEY: ${SUPABASE_ANON_KEY}
      ENVIRONMENT: development
      CORS_ORIGINS: '["http://localhost:3000"]'
    volumes:
      - ./backend:/app
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  # ─── Celery Worker ────────────────────────────────
  celery_worker:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: finva_celery_worker
    restart: unless-stopped
    environment:
      DATABASE_URL: postgresql+asyncpg://finva:finva_dev_password@db:5432/finva_db
      REDIS_URL: redis://redis:6379
      GEMINI_API_KEY: ${GEMINI_API_KEY}
    volumes:
      - ./backend:/app
    depends_on:
      - db
      - redis
    command: celery -A app.tasks.celery_app worker --loglevel=info

  # ─── Celery Beat (Scheduler) ──────────────────────
  celery_beat:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: finva_celery_beat
    restart: unless-stopped
    environment:
      DATABASE_URL: postgresql+asyncpg://finva:finva_dev_password@db:5432/finva_db
      REDIS_URL: redis://redis:6379
      REDBEAT_REDIS_URL: redis://redis:6379/1
      GEMINI_API_KEY: ${GEMINI_API_KEY}
    volumes:
      - ./backend:/app
    depends_on:
      - db
      - redis
    command: celery -A app.tasks.celery_app beat --loglevel=info --scheduler redbeat.RedBeatScheduler

  # ─── Next.js Frontend ─────────────────────────────
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    container_name: finva_frontend
    restart: unless-stopped
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8000
      NEXT_PUBLIC_WS_URL: ws://localhost:8000
    volumes:
      - ./frontend:/app
      - /app/node_modules
      - /app/.next
    ports:
      - "3000:3000"
    depends_on:
      - backend
    command: npm run dev

  # ─── Adminer (DB Yönetim UI) ─────────────────────
  adminer:
    image: adminer:latest
    container_name: finva_adminer
    restart: unless-stopped
    ports:
      - "8001:8080"
    depends_on:
      - db

volumes:
  postgres_data:
```

---

## Backend Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.12-slim

WORKDIR /app

# Sistem bağımlılıkları
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Python bağımlılıkları
COPY pyproject.toml poetry.lock ./
RUN pip install poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-dev

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Backend pyproject.toml (Bağımlılıklar)

```toml
[tool.poetry.dependencies]
python = "^3.12"
fastapi = "^0.111.0"
uvicorn = {extras = ["standard"], version = "^0.30.0"}
sqlalchemy = {extras = ["asyncio"], version = "^2.0.0"}
asyncpg = "^0.29.0"
alembic = "^1.13.0"
pydantic = {extras = ["email"], version = "^2.7.0"}
pydantic-settings = "^2.2.0"
python-jose = {extras = ["cryptography"], version = "^3.3.0"}
passlib = {extras = ["bcrypt"], version = "^1.7.4"}
python-multipart = "^0.0.9"
celery = {extras = ["redis"], version = "^5.3.0"}
celery-redbeat = "^2.2.0"    # Redis-tabanlı Celery Beat scheduler
redis = "^5.0.0"
google-generativeai = "^0.7.0"
openai = "^1.30.0"        # OpenRouter için (base_url değiştirilir)
langgraph = "^0.2.0"
langgraph-checkpoint-redis = "^0.0.6"  # RedisSaver için gerekli
langchain-core = "^0.2.0"
httpx = "^0.27.0"
python-dateutil = "^2.9.0"
```

---

## Frontend Dockerfile.dev

```dockerfile
# frontend/Dockerfile.dev
FROM node:20-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 3000
CMD ["npm", "run", "dev"]
```

## Frontend package.json (Bağımlılıklar)

```json
{
  "dependencies": {
    "next": "14.2.3",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "typescript": "^5.4.0",
    "@tanstack/react-query": "^5.40.0",
    "zustand": "^4.5.0",
    "react-hook-form": "^7.51.0",
    "zod": "^3.23.0",
    "socket.io-client": "^4.7.0",
    "recharts": "^2.12.0",
    "framer-motion": "^11.2.0",
    "date-fns": "^3.6.0",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.3.0"
  },
  "devDependencies": {
    "tailwindcss": "^3.4.0",
    "autoprefixer": "^10.4.0",
    "eslint": "^8.57.0",
    "@typescript-eslint/eslint-plugin": "^7.0.0"
  }
}
```

---

## Kullanışlı Komutlar

```bash
# Tüm servisleri başlat
docker-compose up --build

# Sadece backend
docker-compose up backend redis db

# DB migration'ları
docker-compose exec backend alembic upgrade head

# Yeni migration oluştur
docker-compose exec backend alembic revision --autogenerate -m "add notifications table"

# Demo veri yükle
docker-compose exec backend python scripts/seed_demo_data.py

# Backend logları
docker-compose logs -f backend

# Celery worker logları
docker-compose logs -f celery_worker

# DB'ye doğrudan bağlan
docker-compose exec db psql -U finva -d finva_db

# Redis'e bağlan
docker-compose exec redis redis-cli

# Tüm container'ları durdur ve volume'ları temizle (sıfırdan başlamak için)
docker-compose down -v
```

---

## init.sql (PostgreSQL ilk kurulum)

```sql
-- backend/scripts/init.sql
-- Docker ilk başladığında çalışır

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- pg_cron extension (bildirimler için - production'da)
-- CREATE EXTENSION IF NOT EXISTS "pg_cron";

-- RLS context function
CREATE OR REPLACE FUNCTION set_user_context(p_user_id UUID)
RETURNS VOID AS $$
BEGIN
    PERFORM set_config('app.current_user_id', p_user_id::text, TRUE);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
```
