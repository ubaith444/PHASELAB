"""Baseline package import tests for PHASELAB."""

import importlib

SUBPACKAGES = (
    "phaselab",
    "phaselab.core",
    "phaselab.config",
    "phaselab.video",
    "phaselab.vision",
    "phaselab.models",
    "phaselab.tracking",
    "phaselab.analytics",
    "phaselab.database",
)


def test_subpackage_imports() -> None:
    for name in SUBPACKAGES:
        module = importlib.import_module(name)
        assert module is not None
