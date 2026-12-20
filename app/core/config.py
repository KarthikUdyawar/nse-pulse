"""Application configuration via environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "NSE Pulse"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./data/nse_pulse.db"

    rss_fetch_interval_minutes: int = 15
    rss_request_timeout: int = 60
    rss_max_retries: int = 3
    rss_max_concurrency: int = 5

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3:8b"
    ollama_timeout: int = 90

    ai_batch_size: int = 5
    ai_max_retries: int = 3

    dashboard_port: int = 8501
    api_port: int = 8000

    # Comma-separated browser origins allowed to call the API.
    cors_origins: str = "http://localhost:8501"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
