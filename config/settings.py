"""Configuration module for TIKI Consumer Trend Analytics System.

Handles environment variables, paths, and application settings.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """Application settings class."""

    def __init__(self) -> None:
        self.app_name: str = "TIKI Consumer Trend Analytics System"
        self.version: str = "1.0.0"
        self.app_env: str = os.getenv("APPLICATION_ENV", "development").lower()

        # Paths
        self.base_dir: Path = BASE_DIR
        self.config_dir: Path = BASE_DIR / "config"
        self.data_dir: Path = Path(os.getenv("DATA_DIRECTORY", str(BASE_DIR / "data")))
        self.raw_data_dir: Path = Path(
            os.getenv("RAW_DATA_DIRECTORY", str(self.data_dir / "raw"))
        )
        self.processed_data_dir: Path = Path(
            os.getenv("PROCESSED_DATA_DIRECTORY", str(self.data_dir / "processed"))
        )
        self.analytics_data_dir: Path = Path(
            os.getenv("ANALYTICS_DATA_DIRECTORY", str(self.data_dir / "analytics"))
        )
        self.cache_dir: Path = Path(
            os.getenv("CACHE_DIRECTORY", str(self.data_dir / "cache"))
        )
        self.logs_dir: Path = BASE_DIR / "logs"

        # DuckDB path
        default_duckdb = self.analytics_data_dir / "tiki_analytics.duckdb"
        self.duckdb_path: Path = Path(os.getenv("DUCKDB_PATH", str(default_duckdb)))

        # Google Drive & Sheets Integration
        self.google_drive_folder_id: Optional[str] = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
        self.google_credentials_path: Optional[str] = os.getenv(
            "GOOGLE_CREDENTIALS_PATH"
        )
        self.google_oauth_client_secrets_path: Optional[str] = os.getenv(
            "GOOGLE_OAUTH_CLIENT_SECRETS_PATH"
        )
        self.google_oauth_token_path: Optional[str] = os.getenv(
            "GOOGLE_OAUTH_TOKEN_PATH"
        )

        # Refresh settings
        self.data_refresh_interval: int = int(
            os.getenv("DATA_REFRESH_INTERVAL", "86400")
        )
        self.auto_refresh_enabled: bool = (
            os.getenv("AUTO_REFRESH_ENABLED", "false").lower() == "true"
        )

        # Logging
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
        self.log_file: Path = Path(
            os.getenv("LOG_FILE", str(self.logs_dir / "system.log"))
        )

        # Ensure core directories exist
        for directory in [
            self.data_dir,
            self.raw_data_dir,
            self.processed_data_dir,
            self.analytics_data_dir,
            self.cache_dir,
            self.logs_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

    @property
    def has_google_credentials(self) -> bool:
        """Check if Google Drive/Sheets credentials file actually exists and is accessible."""
        if self.google_credentials_path:
            p = Path(self.google_credentials_path)
            if not p.is_absolute():
                p = self.base_dir / p
            return p.exists() and p.is_file()
        return False

    @property
    def resolved_credentials_path(self) -> Optional[Path]:
        """Return resolved absolute path to credentials if present."""
        if self.google_credentials_path:
            p = Path(self.google_credentials_path)
            if not p.is_absolute():
                p = self.base_dir / p
            if p.exists():
                return p
        return None


settings = Settings()
