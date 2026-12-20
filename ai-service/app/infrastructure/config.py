from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql+psycopg://beacon_user:change_me_in_production@localhost:5432/beacon_rag"

    # Security
    internal_service_token: str = "change_me_shared_internal_token"

    # Provider selection: auto | gemini | openai
    ai_provider: str = "auto"

    # Google Gemini (Free Tier via Google AI Studio)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_fallback_model: str = "gemini-2.5-flash"
    gemini_file_search_store: str = ""
    gemini_store_display_name: str = "optibot-kb-store"

    # OpenAI (Optional / Fallback)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_vector_store_id: str = ""
    openai_vector_store_name: str = "optibot-kb-store"
    openai_chunk_max_tokens: int = 800
    openai_chunk_overlap_tokens: int = 200

    # Pollinations.ai Text Fallback (OpenAI-compatible)
    pollinations_api_key: str = ""
    pollinations_base_url: str = "https://gen.pollinations.ai/v1"
    pollinations_model: str = "openai"

    # Scraping
    zendesk_base_url: str = "https://support.example.com"
    zendesk_locale: str = "en-us"
    zendesk_max_articles: int = 50
    zendesk_extra_queries: str = "youtube"
    scraper_timeout_seconds: int = 30
    articles_output_dir: str = "./data/articles"

    # Logging
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
