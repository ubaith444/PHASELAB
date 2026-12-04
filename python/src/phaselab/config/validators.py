"""Validation constants and helpers for PHASELAB configuration."""

from __future__ import annotations

SUPPORTED_DEVICES = frozenset({"cpu", "cuda", "mps"})
SUPPORTED_PRECISIONS = frozenset({"float32", "float16", "bfloat16"})
SUPPORTED_ENVIRONMENTS = frozenset({"development", "testing", "production"})
SUPPORTED_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
SUPPORTED_LOG_FORMATS = frozenset({"json", "console"})


def validate_choice(value: str, allowed: frozenset[str], field_name: str) -> str:
    """Validate that a string value is in the allowed set."""
    if value not in allowed:
        options = ", ".join(sorted(allowed))
        raise ValueError(f"Invalid {field_name} '{value}'. Expected one of: {options}")
    return value
