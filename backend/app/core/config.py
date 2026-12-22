from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import json


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://finva:finva_dev_password@localhost:5432/finva_db"
    DATABASE_DIRECT_URL: str | None = None
    REDIS_URL: str = "redis://localhost:6379"
    REDBEAT_REDIS_URL: str = "redis://localhost:6379/1"

    # Auth
    JWT_SECRET_KEY: str = ""  # RS256 private key PEM content
    JWT_PUBLIC_KEY: str = ""  # RS256 public key PEM content
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""

    # AI APIs
    GEMINI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # App
    ENVIRONMENT: str = "development"
    # Uygulamanin onundeki guvenilen proxy sayisi (hiz siniri icin istemci IP'si)
    TRUSTED_PROXY_HOPS: int = 0
    # Ayri Celery worker'i yoksa True: zamanlanmis isler web surecinde calisir
    RUN_JOBS_IN_WEB: bool = False
    # Yonetilen Postgres havuzlayicilari az baglantiya izin verir
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    # Proxy sayisini olcmek icin gecici: kimlik isteklerinde X-Forwarded-For loglanir
    LOG_FORWARDED_FOR: bool = False
    CORS_ORIGINS: str = '["http://localhost:3000"]'

    @property
    def database_url_async(self) -> str:
        url = self.DATABASE_URL
        # SQLite or other schemes can be ignored, but let's handle postgresql
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        return json.loads(self.CORS_ORIGINS)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


settings = Settings()
