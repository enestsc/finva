from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import json


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://finva:finva_dev_password@localhost:5432/finva_db"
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
    CORS_ORIGINS: str = '["http://localhost:3000"]'

    @property
    def cors_origins_list(self) -> List[str]:
        return json.loads(self.CORS_ORIGINS)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


settings = Settings()
