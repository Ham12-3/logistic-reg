"""Application configuration using Pydantic settings."""
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # API Configuration
    api_key: str = "dev-api-key-change-in-production"
    debug: bool = True

    # Database
    database_url: str = "sqlite:///./sla_guard.db"

    # Model Configuration
    model_version: str = "v1"
    model_path: str = "models"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Team Configuration
    default_teams: list[str] = [
        "tier1_support",
        "tier2_support",
        "engineering",
        "billing",
        "security",
    ]

    # Category to Team Mapping
    category_team_mapping: dict[str, str] = {
        "technical": "tier1_support",
        "billing": "billing",
        "security": "security",
        "feature_request": "engineering",
        "bug": "engineering",
        "general": "tier1_support",
        "account": "tier1_support",
        "integration": "tier2_support",
    }

    # Team Fallback Order
    team_fallback_order: dict[str, list[str]] = {
        "tier1_support": ["tier2_support", "engineering"],
        "tier2_support": ["tier1_support", "engineering"],
        "engineering": ["tier2_support", "tier1_support"],
        "billing": ["tier1_support", "tier2_support"],
        "security": ["engineering", "tier2_support"],
    }

    @property
    def models_dir(self) -> Path:
        """Get the models directory path."""
        path = Path(self.model_path)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_breach_model_path(self, version: Optional[str] = None) -> Path:
        """Get the breach model file path."""
        v = version or self.model_version
        return self.models_dir / f"breach_model_{v}.joblib"

    def get_escalation_model_path(self, version: Optional[str] = None) -> Path:
        """Get the escalation model file path."""
        v = version or self.model_version
        return self.models_dir / f"escalation_model_{v}.joblib"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
