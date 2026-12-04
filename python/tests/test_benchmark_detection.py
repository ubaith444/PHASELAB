"""Unit tests for Phase 1.2.10 benchmark script and JSON/CSV export."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from benchmark_detection import run_benchmark


def test_benchmark_generates_valid_json_and_csv(tmp_path: Path) -> None:
    weights = Path("models/pretrained/yolo11n.pt")
    if not weights.is_file():
        return

    out_json = tmp_path / "bench.json"
    report = run_benchmark(
        model_name="yolo11n",
        weights_path=weights,
        imgsz=640,
        num_frames=3,
        width=640,
        height=360,
        output_path=out_json,
    )
    assert out_json.is_file()
    assert out_json.with_suffix(".csv").is_file()
    loaded = json.loads(out_json.read_text(encoding="utf-8"))
    assert loaded["warm_inference"]["total_ms"]["p95"] >= loaded["warm_inference"]["total_ms"]["median"]
    assert loaded["warm_inference"]["failures"] == 0
    assert report["cold_start"]["model_load_ms"] > 0.0
