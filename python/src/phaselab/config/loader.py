"""YAML and environment-aware configuration loader for PHASELAB."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import ValidationError

from phaselab.config.settings import PhaselabConfig


class ConfigError(Exception):
    """Raised when configuration files or values are missing or invalid."""


def load_yaml_file(path: Path) -> dict[str, Any]:
    """Safely load a YAML file and ensure the root is a mapping."""
    if not path.is_file():
        raise ConfigError(f"Missing configuration file: {path}")

    try:
        raw_text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML syntax in {path}: {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Unable to read configuration file {path}: {exc}") from exc

    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"Configuration file {path} must contain a YAML mapping at root.")
    return data


def _apply_env_overrides(merged: dict[str, Any]) -> None:
    """Apply PHASELAB_* environment variable overrides in-place."""
    if (env_val := os.getenv("PHASELAB_ENV")) is not None and env_val != "":
        merged["environment"] = env_val

    db = merged.setdefault("database", {})
    if isinstance(db, dict):
        if (host := os.getenv("PHASELAB_DATABASE_HOST")) is not None and host != "":
            db["host"] = host
        if (port := os.getenv("PHASELAB_DATABASE_PORT")) is not None and port != "":
            db["port"] = port
        if (name := os.getenv("PHASELAB_DATABASE_NAME")) is not None and name != "":
            db["database"] = name
        if (user := os.getenv("PHASELAB_DATABASE_USER")) is not None and user != "":
            db["user"] = user
        if (password := os.getenv("PHASELAB_DATABASE_PASSWORD")) is not None and password != "":
            db["password"] = password

    log_cfg = merged.setdefault("logging", {})
    if isinstance(log_cfg, dict):
        if (level := os.getenv("PHASELAB_LOGGING_LEVEL")) is not None and level != "":
            log_cfg["level"] = level
        if (fmt := os.getenv("PHASELAB_LOGGING_FORMAT")) is not None and fmt != "":
            log_cfg["format"] = fmt

    hw_cfg = merged.setdefault("hardware", {})
    if isinstance(hw_cfg, dict):
        if (device := os.getenv("PHASELAB_HARDWARE_DEVICE")) is not None and device != "":
            hw_cfg["device"] = device


def load_config(
    config_dir: Path | str = "configs",
    env_file: Path | str | None = ".env",
    environment: str | None = None,
) -> PhaselabConfig:
    """Load, merge, override, and validate PHASELAB configuration."""
    if env_file is not None:
        env_path = Path(env_file)
        if env_path.is_file():
            load_dotenv(dotenv_path=env_path, override=False)

    base_dir = Path(config_dir)
    if not base_dir.is_dir():
        raise ConfigError(f"Configuration directory does not exist: {base_dir}")

    env_name = (environment or os.getenv("PHASELAB_ENV") or "development").lower()
    env_yaml = base_dir / f"{env_name}.yaml"

    hardware_data = load_yaml_file(base_dir / "hardware.yaml")
    processing_data = load_yaml_file(base_dir / "processing.yaml")
    app_data = load_yaml_file(env_yaml)

    merged: dict[str, Any] = {}
    merged.update(hardware_data)
    merged.update(processing_data)
    merged.update(app_data)

    _apply_env_overrides(merged)

    try:
        return PhaselabConfig.model_validate(merged)
    except ValidationError as exc:
        # Format field locations and messages without echoing secret input values.
        details = "; ".join(
            f"{'.'.join(str(part) for part in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        )
        raise ConfigError(f"Configuration validation failed: {details}") from exc
