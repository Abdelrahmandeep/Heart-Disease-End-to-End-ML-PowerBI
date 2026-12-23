"""
Heart Disease Prediction API — FastAPI Configuration
=====================================================
Loads settings from environment variables using pydantic-settings.
Threshold and model metadata are loaded dynamically from winning_config.json
when present (no stale hardcoded threshold or model metrics).
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ── App ──────────────────────────────────────────────
    APP_NAME: str = "Heart Disease Prediction API"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False

    # ── Database ─────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://admin:heartdisease2026@localhost:5433/heart_disease_db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # ── JWT Auth ─────────────────────────────────────────
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── ML Model Artifacts (verified pipeline bundle) ────
    MODEL_DIR: str = "app/ml"
    MODEL_PATH: str = "app/ml/winning_model.pkl"
    SCALER_PATH: str = "app/ml/scaler.pkl"
    FEATURE_NAMES_PATH: str = "app/ml/feature_names.pkl"
    YOUDEN_THRESHOLD: float = 0.5  # Overridden at runtime from winning_config.json

    # ── CORS ─────────────────────────────────────────────
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "https://localhost:3000",
    ]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()
