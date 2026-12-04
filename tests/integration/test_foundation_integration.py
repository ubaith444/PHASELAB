"""Phase 0.7 Foundation Integration & Reproducibility Audit tests."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
import psycopg
import pytest
import torch

from phaselab.config import load_config
from phaselab.core.hardware import detect_hardware


def test_python_config_and_hardware_integration() -> None:
    cfg = load_config(config_dir=Path("configs"), env_file=None)
    assert cfg.environment == "development"
    hw = detect_hardware()
    assert hw.cpu_available is True


def test_pytorch_cpu_and_opencv_integration(tmp_path: Path) -> None:
    tensor = torch.ones((2, 2), device="cpu")
    assert float((tensor @ tensor).sum().item()) == 8.0

    img = np.zeros((32, 32, 3), dtype=np.uint8)
    img[8:24, 8:24] = (0, 255, 0)
    gray = cv2.cvtColor(cv2.resize(img, (16, 16)), cv2.COLOR_BGR2GRAY)
    out = tmp_path / "synthetic.png"
    assert cv2.imwrite(str(out), gray)
    loaded = cv2.imread(str(out), cv2.IMREAD_GRAYSCALE)
    assert loaded is not None and loaded.shape == (16, 16)


def test_pyo3_rust_extension_integration() -> None:
    import phaselab_core

    ver = phaselab_core.core_version()
    assert isinstance(ver, str) and len(ver) > 0


def test_postgresql_crud_rollback_and_failure_handling() -> None:
    dsn = (
        f"host={os.getenv('POSTGRES_HOST', 'localhost')} "
        f"port={os.getenv('POSTGRES_PORT', '5432')} "
        f"dbname={os.getenv('POSTGRES_DB', 'phaselab')} "
        f"user={os.getenv('POSTGRES_USER', 'phaselab')} "
        f"password={os.getenv('POSTGRES_PASSWORD', 'changeme')}"
    )
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE TEMP TABLE _p07_audit (id INT PRIMARY KEY, name TEXT)")
            cur.execute("INSERT INTO _p07_audit VALUES (1, 'alpha')")
            cur.execute("UPDATE _p07_audit SET name = 'beta' WHERE id = 1")
            cur.execute("SELECT name FROM _p07_audit WHERE id = 1")
            assert cur.fetchone()[0] == "beta"
            cur.execute("SAVEPOINT sp_audit")
            cur.execute("INSERT INTO _p07_audit VALUES (2, 'rollback_row')")
            cur.execute("ROLLBACK TO SAVEPOINT sp_audit")
            cur.execute("SELECT count(*) FROM _p07_audit")
            assert cur.fetchone()[0] == 1
            cur.execute("DELETE FROM _p07_audit WHERE id = 1")
            cur.execute("DROP TABLE _p07_audit")
        conn.commit()

    with pytest.raises(psycopg.OperationalError):
        psycopg.connect("host=localhost port=59999 dbname=nonexistent connect_timeout=1")


def test_ffmpeg_synthetic_video_pipeline(tmp_path: Path) -> None:
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        pytest.skip("FFmpeg/FFprobe not installed on PATH")

    vid = tmp_path / "test_video.mp4"
    subprocess.run(
        [
            ffmpeg_bin, "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=25",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(vid),
        ],
        check=True,
        capture_output=True,
    )
    assert vid.is_file()
