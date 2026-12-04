"""Runtime hardware detection for PHASELAB (separate from config schema validation)."""

from __future__ import annotations

import ctypes
import os
import sys
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CudaDeviceInfo:
    """Information about a single CUDA-capable GPU."""

    index: int
    name: str
    total_memory_mb: float


@dataclass(frozen=True)
class HardwareReport:
    """Runtime hardware capabilities detected on the host."""

    cpu_available: bool
    cuda_available: bool
    mps_available: bool
    available_system_memory_mb: float | None
    cuda_devices: list[CudaDeviceInfo] = field(default_factory=list)


def _get_available_system_memory_mb() -> float | None:
    """Return available physical RAM in MB without external dependencies."""
    if sys.platform == "win32":
        class _MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = _MemoryStatusEx()
        stat.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return round(stat.ullAvailPhys / (1024 * 1024), 2)
        return None

    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_AVPHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            return round((pages * page_size) / (1024 * 1024), 2)
        except (ValueError, OSError):
            return None
    return None


def detect_hardware() -> HardwareReport:
    """Probe PyTorch CPU/CUDA/MPS availability and host memory."""
    import torch

    cpu_available = True
    try:
        _ = torch.zeros(1, device="cpu")
    except Exception:
        cpu_available = False

    cuda_available = bool(torch.cuda.is_available())
    cuda_devices: list[CudaDeviceInfo] = []
    if cuda_available:
        for idx in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(idx)
            cuda_devices.append(
                CudaDeviceInfo(
                    index=idx,
                    name=props.name,
                    total_memory_mb=round(props.total_memory / (1024 * 1024), 2),
                )
            )

    mps_backend = getattr(torch.backends, "mps", None)
    mps_available = bool(mps_backend is not None and mps_backend.is_available())

    return HardwareReport(
        cpu_available=cpu_available,
        cuda_available=cuda_available,
        mps_available=mps_available,
        available_system_memory_mb=_get_available_system_memory_mb(),
        cuda_devices=cuda_devices,
    )
