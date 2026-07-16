from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./shortener.db"
    base_url: str = "http://localhost:8000"
    api_key: str = ""
    code_length: int = 7
    rate_limit_per_minute: int = 20
    max_url_length: int = 2048
    blocked_hosts: set[str] = {
        "localhost",
        "127.0.0.1",
        "0.0.0.0",  # nosec B104
        "::1",
        "169.254.169.254",
        "metadata.google.internal",
    }


@lru_cache
def get_settings() -> Settings:
    return Settings()
