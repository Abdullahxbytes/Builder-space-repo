"""Environment-backed settings for the API and Groq client."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env")


def _split_origins(value: str) -> tuple[str, ...]:
    return tuple(origin.strip().rstrip("/") for origin in value.split(",") if origin.strip())


@dataclass(frozen=True)
class Settings:
    groq_api_key: str | None
    groq_base_url: str
    groq_primary_model: str
    groq_retry_model: str
    groq_timeout_seconds: float
    allowed_origins: tuple[str, ...]


def get_settings() -> Settings:
    """Read settings at app creation, allowing tests to patch the environment first."""
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY") or None,
        groq_base_url=os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/"),
        groq_primary_model=os.getenv("GROQ_PRIMARY_MODEL", "openai/gpt-oss-120b"),
        groq_retry_model=os.getenv("GROQ_RETRY_MODEL", "openai/gpt-oss-20b"),
        groq_timeout_seconds=float(os.getenv("GROQ_TIMEOUT_SECONDS", "6.0")),
        allowed_origins=_split_origins(
            os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        ),
    )
