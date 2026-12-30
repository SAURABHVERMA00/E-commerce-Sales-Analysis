"""Application settings, read from environment variables or backend/.env."""

import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_ANALYSIS_ROOT = PROJECT_ROOT / "analysis"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "E-commerce Analytics API"
    app_version: str = "1.0.0"

    # Folder that contains the existing analysis package (src/) and dataset/.
    analysis_root: Path = DEFAULT_ANALYSIS_ROOT
    raw_data_path: Path | None = None
    # The dataset the API is serving right now: cleaned rows plus the profile
    # that describes them. Replaced when a new file is uploaded.
    processed_dir: Path = BACKEND_DIR / "app" / "data" / "processed"
    # The bundled sample dataset, copied into processed_dir when that is empty
    # and when the user asks to go back to the sample.
    sample_dir: Path = BACKEND_DIR / "app" / "data" / "sample"
    # Uploaded files wait here between "inspect" and "activate".
    uploads_dir: Path = BACKEND_DIR / "app" / "data" / "uploads"
    max_upload_mb: int = 200

    # Store connectors (Shopify, WooCommerce, any URL).
    # The server calls addresses typed into a form, so by default it refuses
    # local and private network addresses. Turn this on only to connect to a
    # shop on your own machine or network.
    connector_allow_private_hosts: bool = False
    connector_timeout_seconds: float = 30
    connector_max_pages: int = 2000
    # Folder with the notebook's written outputs (business_insights.md, key_metrics.csv).
    reports_dir: Path = PROJECT_ROOT / "reports"

    # Comma-separated list of origins allowed to call the API from a browser.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # How many different filter combinations to keep computed in memory.
    view_cache_size: int = 64

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_raw_data_path(self) -> Path:
        return self.raw_data_path or self.analysis_root / "dataset" / "Amazon Sale Report.csv"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    # The API reuses the analysis code in <analysis_root>/src instead of
    # duplicating it, so that folder has to be importable.
    analysis_root = str(settings.analysis_root)
    if analysis_root not in sys.path:
        sys.path.insert(0, analysis_root)
    return settings
