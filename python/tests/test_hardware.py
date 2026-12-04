"""Tests for runtime hardware detection."""

from __future__ import annotations

from phaselab.core.hardware import HardwareReport, detect_hardware


def test_detect_hardware_returns_report() -> None:
    report = detect_hardware()
    assert isinstance(report, HardwareReport)
    assert report.cpu_available is True
    assert isinstance(report.cuda_available, bool)
    assert isinstance(report.mps_available, bool)
    assert report.available_system_memory_mb is None or report.available_system_memory_mb > 0
    if not report.cuda_available:
        assert report.cuda_devices == []
