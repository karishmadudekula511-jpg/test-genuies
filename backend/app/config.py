"""Application configuration using environment variables and runtime overrides."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = BASE_DIR / "storage"
SCREENSHOTS_DIR = ARTIFACTS_DIR / "screenshots"
EXPORTS_DIR = ARTIFACTS_DIR / "exports"
SCRIPTS_DIR = ARTIFACTS_DIR / "scripts"

for _d in (ARTIFACTS_DIR, SCREENSHOTS_DIR, EXPORTS_DIR, SCRIPTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    APP_NAME: str = "TestGenius AI"
    APP_ENV: str = "development"
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'testgenius.db').as_posix()}"

    # LLM settings
    LLM_PROVIDER: str = "mock"  # openai | gemini | openai_compatible | mock
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_TIMEOUT_SECONDS: int = 45

    # Security & SSRF
    ANALYSIS_TIMEOUT_SECONDS: int = 25
    MAX_PAGE_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 MB
    MAX_REDIRECTS: int = 5
    ALLOW_PRIVATE_NETWORKS: bool = False

    # Automation
    ALLOW_AUTOMATION_EXECUTION: bool = True
    AUTOMATION_TIMEOUT_SECONDS: int = 30

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Auth / JWT
    JWT_SECRET_KEY: str = "dev-testgenius-secret-change-in-production"
    JWT_EXPIRE_MINUTES: int = 1440

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
