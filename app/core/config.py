"""
Centralized application settings.

Reads from environment variables (with .env support) and the model registry
to resolve paths to the active model version.
"""

import json
import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


# Project root: two levels up from this file (app/core/config.py -> project root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
OUTPUTS_DIR = ARTIFACTS_DIR / "outputs"
DATA_DIR = PROJECT_ROOT / "data"
REGISTRY_PATH = ARTIFACTS_DIR / "registry.json"


def get_active_model_version() -> str:
    """Read registry.json and return the active model version string (e.g. 'v1')."""
    if not REGISTRY_PATH.exists():
        raise FileNotFoundError(
            f"Model registry not found at {REGISTRY_PATH}. "
            "Run the training pipeline first (python -m training.train)."
        )
    with open(REGISTRY_PATH, "r") as f:
        registry = json.load(f)
    return registry["active_version"]


class Settings(BaseSettings):
    """Application settings, populated from environment variables."""

    # --- App ---
    APP_NAME: str = "Insurance Fraud Detection API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    # Log file: path for rotating file handler (empty = stdout only)
    LOG_FILE: Optional[str] = None
    # Rotate when file reaches this size (bytes). Default 10 MB.
    LOG_FILE_MAX_BYTES: int = 10 * 1024 * 1024
    # Number of archived log files to keep (e.g. app.log.1, app.log.2, ...)
    LOG_FILE_BACKUP_COUNT: int = 5

    # --- Model ---
    # Override to pin a specific version (e.g. "v1"); None = use registry active
    MODEL_VERSION: Optional[str] = None

    # --- LLM (for future agentic layer) ---
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"

    # --- Server ---
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    # --- Derived paths (not from env) ---

    @property
    def active_model_version(self) -> str:
        """Resolved model version: env override or registry active."""
        if self.MODEL_VERSION:
            return self.MODEL_VERSION
        return get_active_model_version()

    @property
    def model_dir(self) -> Path:
        """Path to the active model version directory."""
        return MODELS_DIR / self.active_model_version

    @property
    def model_path(self) -> Path:
        return self.model_dir / "fraud_model.pkl"

    @property
    def feature_columns_path(self) -> Path:
        return self.model_dir / "feature_columns.pkl"

    @property
    def preprocessing_info_path(self) -> Path:
        return self.model_dir / "preprocessing_info.pkl"

    @property
    def metadata_path(self) -> Path:
        return self.model_dir / "metadata.json"

    # --- Severity model paths ---

    @property
    def severity_model_dir(self) -> Path:
        """Path to the severity model version directory."""
        return MODELS_DIR / "severity_v1"

    @property
    def severity_model_path(self) -> Path:
        return self.severity_model_dir / "xgboost_regressor.pkl"

    @property
    def severity_label_encoders_path(self) -> Path:
        return self.severity_model_dir / "label_encoders.pkl"

    @property
    def severity_feature_names_path(self) -> Path:
        return self.severity_model_dir / "feature_names.pkl"

    @property
    def severity_metadata_path(self) -> Path:
        return self.severity_model_dir / "metadata.json"


# Singleton instance
settings = Settings()
