"""Configuração da aplicação — lê do ambiente / .env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Secrets do Docker: um arquivo por campo (ex.: /run/secrets/admin_token).
# Variável de ambiente e .env têm prioridade sobre eles.
_SECRETS_DIR = Path("/run/secrets")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        secrets_dir=_SECRETS_DIR if _SECRETS_DIR.is_dir() else None,
    )

    database_url: str = "postgresql://ff15:ff15@localhost:5432/ff15"
    riot_api_key: str | None = None
    admin_token: str | None = None
    # No ambiente, em JSON: CORS_ORIGINS=["https://exemplo.com"]
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
