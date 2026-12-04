"""Tests for Phase 1.0 benchmark environment snapshot."""

from __future__ import annotations

from phaselab.core.benchmark import capture_benchmark_environment


def test_capture_benchmark_environment() -> None:
    env = capture_benchmark_environment()
    assert env.python_version.startswith("3.11")
    assert env.os_platform
    assert env.opencv_version is not None
    assert env.torch_version is not None
    assert env.ffmpeg_version is not None
    assert env.rust_version is not None
