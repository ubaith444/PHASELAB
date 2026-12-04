"""Reusable 90-minute real-match soak-test runner for PHASELAB Phase 1.1."""

from __future__ import annotations

import argparse
from pathlib import Path

from phaselab.config.settings import IngestionSettings
from phaselab.video.decoder import SequentialVideoDecoder
from phaselab.video.ingestion import ingest_video
from phaselab.video.metadata_extractor import extract_video_metadata
from phaselab.video.pipeline import BoundedVideoPipeline, PipelineSettings
from phaselab.video.preprocessing import FramePreprocessor, PreprocessingSettings


def run_soak(video_path: Path, storage_dir: Path) -> None:
    ingested = ingest_video(video_path, IngestionSettings(storage_dir=str(storage_dir)))
    meta = extract_video_metadata(ingested.storage_path, video_id=ingested.video_id)
    pre = FramePreprocessor(PreprocessingSettings(max_width=1280, max_height=720))
    pipe = BoundedVideoPipeline(PipelineSettings(queue_capacity=16))

    with SequentialVideoDecoder(ingested.storage_path, video_id=ingested.video_id) as dec:
        metrics = pipe.run(dec.iter_frames(), lambda f: f.frame_index)

    print("INGESTED:", ingested.model_dump())
    print("METADATA:", meta.model_dump())
    print("PIPELINE_METRICS:", metrics.model_dump())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PHASELAB Phase 1.1 90-minute soak test")
    parser.add_argument("video_path", type=Path)
    parser.add_argument("--storage-dir", type=Path, default=Path("datasets/raw/ingested"))
    args = parser.parse_args()
    run_soak(args.video_path, args.storage_dir)
