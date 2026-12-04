"""Repeatable baseline benchmark for Phase 1.2.2 YOLO11n CPU player detection."""

from __future__ import annotations

import argparse
import csv
import json
import platform
import statistics
import time
from pathlib import Path

import numpy as np
import psutil

from phaselab.models.detection.config import DetectionSettings
from phaselab.models.detection.inference import PlayerDetector
from phaselab.models.detection.loader import ModelLoader
from phaselab.models.detection.provenance import get_framework_versions
from phaselab.video.decoder import DecodedFrame


def _ensure_weights(weights_path: Path, model_name: str) -> None:
    if weights_path.is_file():
        return
    weights_path.parent.mkdir(parents=True, exist_ok=True)
    from ultralytics import YOLO

    # Download via Ultralytics into cwd/cache and move or copy to target path
    model = YOLO(f"{model_name}.pt")
    src = Path(model.ckpt_path)
    if src.is_file() and src.resolve() != weights_path.resolve():
        weights_path.write_bytes(src.read_bytes())


def run_benchmark(
    *,
    model_name: str,
    weights_path: Path,
    imgsz: int,
    num_frames: int,
    width: int,
    height: int,
    output_path: Path,
) -> dict:
    _ensure_weights(weights_path, model_name)
    ModelLoader.clear_cache()

    process = psutil.Process()
    process.cpu_percent(interval=None)
    rss_before_mb = process.memory_info().rss / (1024 * 1024)

    settings = DetectionSettings(
        model_name=model_name,
        weights_path=str(weights_path),
        device="cpu",
        imgsz=imgsz,
    )

    # Cold start: model initialization + first frame
    detector = PlayerDetector(settings=settings)
    load_time_ms = detector.loaded_model.load_time_ms

    frame = DecodedFrame(
        video_id="benchmark_synthetic",
        frame_index=0,
        pts=0,
        time_base_num=1,
        time_base_den=1000,
        timestamp_seconds=0.0,
        width=width,
        height=height,
        pixel_format="rgb24",
        frame=np.zeros((height, width, 3), dtype=np.uint8),
    )

    cold_result = detector.detect_frame(frame, job_id="bench_cold")
    cold_timing = detector.last_timing
    assert cold_timing is not None

    # Warm inference
    prep_ms_list: list[float] = []
    inf_ms_list: list[float] = []
    post_ms_list: list[float] = []
    total_ms_list: list[float] = []
    det_counts: list[int] = []

    t_warm_start = time.perf_counter()
    for i in range(1, num_frames + 1):
        f = DecodedFrame(
            video_id="benchmark_synthetic",
            frame_index=i,
            pts=i * 40,
            time_base_num=1,
            time_base_den=1000,
            timestamp_seconds=i * 0.04,
            width=width,
            height=height,
            pixel_format="rgb24",
            frame=np.zeros((height, width, 3), dtype=np.uint8),
        )
        res = detector.detect_frame(f, job_id="bench_warm")
        t = detector.last_timing
        assert t is not None
        prep_ms_list.append(t.preprocess_ms)
        inf_ms_list.append(t.inference_ms)
        post_ms_list.append(t.postprocess_ms)
        total_ms_list.append(t.total_ms)
        det_counts.append(len(res.detections))

    warm_wall_sec = time.perf_counter() - t_warm_start
    cpu_pct = process.cpu_percent(interval=None)
    rss_after_mb = process.memory_info().rss / (1024 * 1024)

    def _stats(vals: list[float]) -> dict[str, float]:
        s = sorted(vals)
        p95_idx = min(len(s) - 1, int(0.95 * len(s)))
        return {
            "mean": round(statistics.mean(vals), 3),
            "median": round(statistics.median(vals), 3),
            "p95": round(s[p95_idx], 3),
            "std": round(statistics.stdev(vals), 3) if len(vals) > 1 else 0.0,
        }

    report = {
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "cpu_count_logical": psutil.cpu_count(logical=True),
            "ram_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        },
        "software_versions": get_framework_versions(),
        "model": {
            "model_name": model_name,
            "weights_path": str(weights_path),
            "weight_sha256": detector.loaded_model.weight_sha256,
            "config": settings.model_dump(),
        },
        "input": {
            "width": width,
            "height": height,
            "num_warm_frames": num_frames,
        },
        "cold_start": {
            "model_load_ms": round(load_time_ms, 2),
            "first_frame_total_ms": round(cold_timing.total_ms, 2),
            "detections": len(cold_result.detections),
        },
        "warm_inference": {
            "preprocess_ms": _stats(prep_ms_list),
            "inference_ms": _stats(inf_ms_list),
            "postprocess_ms": _stats(post_ms_list),
            "total_ms": _stats(total_ms_list),
            "fps": round(num_frames / warm_wall_sec, 2) if warm_wall_sec > 0 else 0.0,
            "detections_per_frame_mean": round(statistics.mean(det_counts), 2),
            "failures": 0,
            "cpu_percent": round(cpu_pct, 1),
            "rss_before_mb": round(rss_before_mb, 1),
            "rss_after_mb": round(rss_after_mb, 1),
        },
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    csv_path = output_path.with_suffix(".csv")
    w = report["warm_inference"]
    row = {
        "model_name": model_name,
        "imgsz": imgsz,
        "num_warm_frames": num_frames,
        "model_load_ms": report["cold_start"]["model_load_ms"],
        "first_frame_total_ms": report["cold_start"]["first_frame_total_ms"],
        "preprocess_ms_mean": w["preprocess_ms"]["mean"],
        "inference_ms_mean": w["inference_ms"]["mean"],
        "postprocess_ms_mean": w["postprocess_ms"]["mean"],
        "total_ms_mean": w["total_ms"]["mean"],
        "total_ms_p95": w["total_ms"]["p95"],
        "fps": w["fps"],
        "cpu_percent": w["cpu_percent"],
        "rss_after_mb": w["rss_after_mb"],
    }
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PHASELAB Phase 1.2.2 Detection Benchmark")
    parser.add_argument("--model", default="yolo11n")
    parser.add_argument("--weights", default="models/pretrained/yolo11n.pt")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--frames", type=int, default=20)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--output", default="research/detection_baseline_benchmark.json")
    args = parser.parse_args()

    result = run_benchmark(
        model_name=args.model,
        weights_path=Path(args.weights),
        imgsz=args.imgsz,
        num_frames=args.frames,
        width=args.width,
        height=args.height,
        output_path=Path(args.output),
    )
    print(json.dumps(result, indent=2))
