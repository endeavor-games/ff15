"""Configuração da aplicação — lê do ambiente / .env."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://ff15:ff15@localhost:5432/ff15"
    riot_api_key: str | None = None
    admin_token: str = "ff15-admin-dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()
