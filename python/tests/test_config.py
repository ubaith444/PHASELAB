"""Automated tests for PHASELAB configuration management."""

from __future__ import annotations

from pathlib import Path

import pytest

from phaselab.config import ConfigError, PhaselabConfig, load_config


def _write_valid_configs(cfg_dir: Path) -> None:
    (cfg_dir / "hardware.yaml").write_text(
        "hardware:\n"
        "  device: cpu\n"
        "  workers: 4\n"
        "  precision: float32\n"
        "  max_memory_usage_percent: 80\n"
        "  batch_size: 4\n",
        encoding="utf-8",
    )
    (cfg_dir / "processing.yaml").write_text(
        "video:\n"
        "  target_fps: 25\n"
        "  frame_width: 1280\n"
        "  frame_height: 720\n"
        "  batch_size: 4\n"
        "processing:\n"
        "  frame_skip: 1\n"
        "  enable_parallel_processing: false\n",
        encoding="utf-8",
    )
    (cfg_dir / "development.yaml").write_text(
        "environment: development\n"
        "database:\n"
        "  host: localhost\n"
        "  port: 5432\n"
        "  database: phaselab\n"
        "logging:\n"
        "  level: INFO\n"
        "  format: json\n",
        encoding="utf-8",
    )


def test_successful_yaml_loading_and_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in list(monkeypatch._setitem):  # noqa: SLF001
        pass
    monkeypatch.delenv("PHASELAB_ENV", raising=False)
    _write_valid_configs(tmp_path)

    cfg = load_config(config_dir=tmp_path, env_file=None)
    assert isinstance(cfg, PhaselabConfig)
    assert cfg.environment == "development"
    assert cfg.hardware.device == "cpu"
    assert cfg.video.target_fps == 25
    assert cfg.database.port == 5432
    assert cfg.logging.level == "INFO"


def test_missing_configuration_file(tmp_path: Path) -> None:
    _write_valid_configs(tmp_path)
    (tmp_path / "hardware.yaml").unlink()

    with pytest.raises(ConfigError, match="Missing configuration file"):
        load_config(config_dir=tmp_path, env_file=None)


def test_invalid_yaml_syntax(tmp_path: Path) -> None:
    _write_valid_configs(tmp_path)
    (tmp_path / "hardware.yaml").write_text("hardware:\n  device: [unclosed\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="Invalid YAML syntax"):
        load_config(config_dir=tmp_path, env_file=None)


def test_missing_required_fields(tmp_path: Path) -> None:
    _write_valid_configs(tmp_path)
    (tmp_path / "processing.yaml").write_text("processing:\n  frame_skip: 1\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="Configuration validation failed"):
        load_config(config_dir=tmp_path, env_file=None)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("device", "tpu"),
        ("precision", "int4"),
    ],
)
def test_invalid_hardware_device_or_precision(tmp_path: Path, field: str, value: str) -> None:
    _write_valid_configs(tmp_path)
    (tmp_path / "hardware.yaml").write_text(
        f"hardware:\n  {field}: {value}\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="Configuration validation failed"):
        load_config(config_dir=tmp_path, env_file=None)


@pytest.mark.parametrize(
    ("fps", "width", "height"),
    [
        (0, 1280, 720),
        (25, 0, 720),
        (25, 1280, -1),
    ],
)
def test_invalid_video_dimensions_and_fps(
    tmp_path: Path, fps: int, width: int, height: int
) -> None:
    _write_valid_configs(tmp_path)
    (tmp_path / "processing.yaml").write_text(
        "video:\n"
        f"  target_fps: {fps}\n"
        f"  frame_width: {width}\n"
        f"  frame_height: {height}\n"
        "  batch_size: 4\n"
        "processing:\n"
        "  frame_skip: 1\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="Configuration validation failed"):
        load_config(config_dir=tmp_path, env_file=None)


def test_invalid_database_port(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PHASELAB_DATABASE_PORT", raising=False)
    _write_valid_configs(tmp_path)
    (tmp_path / "development.yaml").write_text(
        "environment: development\n"
        "database:\n"
        "  host: localhost\n"
        "  port: 70000\n"
        "  database: phaselab\n"
        "logging:\n"
        "  level: INFO\n"
        "  format: json\n",
        encoding="utf-8",
    )

    with pytest.raises(ConfigError, match="Configuration validation failed"):
        load_config(config_dir=tmp_path, env_file=None)


def test_environment_variable_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_valid_configs(tmp_path)
    monkeypatch.setenv("PHASELAB_DATABASE_HOST", "db.internal")
    monkeypatch.setenv("PHASELAB_DATABASE_PORT", "5433")
    monkeypatch.setenv("PHASELAB_LOGGING_LEVEL", "DEBUG")

    cfg = load_config(config_dir=tmp_path, env_file=None)
    assert cfg.database.host == "db.internal"
    assert cfg.database.port == 5433
    assert cfg.logging.level == "DEBUG"


def test_secret_not_exposed_in_repr_or_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_valid_configs(tmp_path)
    secret_val = "super_secret_pw_123"
    monkeypatch.setenv("PHASELAB_DATABASE_PASSWORD", secret_val)

    cfg = load_config(config_dir=tmp_path, env_file=None)
    assert secret_val not in repr(cfg)
    assert secret_val not in str(cfg)
    assert cfg.database.password is not None
    assert cfg.database.password.get_secret_value() == secret_val

    # Trigger validation error while secret is set and ensure secret is not echoed
    monkeypatch.setenv("PHASELAB_DATABASE_PORT", "99999")
    with pytest.raises(ConfigError) as exc_info:
        load_config(config_dir=tmp_path, env_file=None)
    assert secret_val not in str(exc_info.value)
