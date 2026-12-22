# backend/Dockerfile
FROM python:3.12-slim

WORKDIR /app

# Sistem bağımlılıkları
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Poetry kurulumu
RUN pip install --no-cache-dir poetry

# Python bağımlılıkları (önce sadece lock dosyaları — cache için)
COPY pyproject.toml poetry.lock* ./
RUN poetry config virtualenvs.create false && \
    poetry install --no-root --no-interaction --no-ansi

COPY . .
# Bayt kodu imajda hazir olsun: kucuk islemcide her acilista derlemek dakika surer
RUN python -m compileall -q /usr/local/lib/python3.12/site-packages /app > /dev/null || true

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
