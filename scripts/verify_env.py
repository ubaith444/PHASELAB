"""PHASELAB Phase 0.1 environment verification script.

Verifies Python 3.11.x, active virtual environment, interpreter path,
pip availability, and required standard library imports.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

REQUIRED_STDLIB_MODULES = (
    "os",
    "sys",
    "pathlib",
    "json",
    "logging",
    "sqlite3",
    "unittest",
)


def main() -> int:
    """Run all environment checks and return 0 on success, 1 on failure."""
    failures: list[str] = []

    version_info = sys.version_info
    print(f"Python version: {version_info.major}.{version_info.minor}.{version_info.micro}")
    if (version_info.major, version_info.minor) != (3, 11):
        failures.append(f"Expected Python 3.11.x, got {version_info.major}.{version_info.minor}")

    in_venv = sys.prefix != sys.base_prefix
    print(f"Virtual environment active: {in_venv}")
    if not in_venv:
        failures.append("Not running inside a virtual environment")

    executable = Path(sys.executable).resolve()
    print(f"Interpreter path: {executable}")

    try:
        pip_proc = subprocess.run(
            [str(executable), "-m", "pip", "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"pip: {pip_proc.stdout.strip()}")
    except (subprocess.SubprocessError, OSError) as exc:
        print(f"pip: FAILED ({exc})")
        failures.append("pip is not available or failed")

    missing_modules: list[str] = []
    for mod in REQUIRED_STDLIB_MODULES:
        try:
            importlib.import_module(mod)
        except ImportError:
            missing_modules.append(mod)

    if missing_modules:
        print(f"Standard library imports: FAIL (missing: {', '.join(missing_modules)})")
        failures.append(f"Missing standard library modules: {', '.join(missing_modules)}")
    else:
        print("Standard library imports: PASS")

    if failures:
        print("\nEnvironment verification: FAIL")
        for err in failures:
            print(f"  - {err}")
        return 1

    print("\nEnvironment verification: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
