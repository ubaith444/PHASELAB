"""Reproducible benchmark environment snapshot (Phase 1.0)."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from phaselab.core.hardware import detect_hardware


def _get_cmd_version(cmd: list[str]) -> str | None:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
        first_line = (proc.stdout or proc.stderr or "").splitlines()
        return first_line[0].strip() if first_line else None
    except Exception:
        return None


def _get_pkg_version(module_name: str) -> str | None:
    try:
        mod = __import__(module_name)
        return getattr(mod, "__version__", "installed")
    except Exception:
        return None


class BenchmarkEnvironment(BaseModel):
    """Captures host hardware and toolchain versions for reproducible benchmarks."""

    schema_version: str = "1.0.0"
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    os_platform: str
    cpu_count: int | None
    available_ram_mb: float | None
    cuda_available: bool
    gpu_names: list[str] = Field(default_factory=list)
    python_version: str
    rust_version: str | None = None
    ffmpeg_version: str | None = None
    opencv_version: str | None = None
    torch_version: str | None = None
    onnxruntime_version: str | None = None


def capture_benchmark_environment() -> BenchmarkEnvironment:
    """Inspect the current host and return a validated BenchmarkEnvironment."""
    hw = detect_hardware()
    return BenchmarkEnvironment(
        os_platform=platform.platform(),
        cpu_count=os.cpu_count(),
        available_ram_mb=hw.available_system_memory_mb,
        cuda_available=hw.cuda_available,
        gpu_names=[d.name for d in hw.cuda_devices],
        python_version=sys.version.split()[0],
        rust_version=_get_cmd_version(["rustc", "--version"]),
        ffmpeg_version=_get_cmd_version(["ffmpeg", "-version"]),
        opencv_version=_get_pkg_version("cv2"),
        torch_version=_get_pkg_version("torch"),
        onnxruntime_version=_get_pkg_version("onnxruntime"),
    )
