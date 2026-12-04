"""PHASELAB configuration management package."""

from phaselab.config.loader import ConfigError, load_config, load_yaml_file
from phaselab.config.settings import (
    DatabaseSettings,
    HardwareSettings,
    LoggingSettings,
    PhaselabConfig,
    ProcessingSettings,
    VideoSettings,
)

__all__ = [
    "ConfigError",
    "DatabaseSettings",
    "HardwareSettings",
    "LoggingSettings",
    "PhaselabConfig",
    "ProcessingSettings",
    "VideoSettings",
    "get_database_url",
    "load_config",
    "load_yaml_file",
]


def get_database_url() -> str:
    """Return canonical SQLAlchemy PostgreSQL URL from PHASELAB_DATABASE_URL or load_config()."""
    import os

    override = os.getenv("PHASELAB_DATABASE_URL")
    if override:
        return override
    db = load_config().database
    user = db.user or "phaselab"
    password = db.password.get_secret_value() or "changeme"
    return f"postgresql+psycopg://{user}:{password}@{db.host}:{db.port}/{db.database}"
