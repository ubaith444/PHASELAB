"""1.7.8 Benchmark: Parquet write/read throughput, SHA-256, and SQLite insert/query."""

from __future__ import annotations

import tempfile
import time
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from phaselab.data.artifacts import compute_sha256
from phaselab.data.contracts import PlayerDetectionContract
from phaselab.data.db_models import MatchORM, Phase17Base, ProcessingJobORM, VideoORM
from phaselab.data.parquet_store import read_contracts_parquet, write_contracts_parquet


def main() -> None:
    n_rows = 20_000
    dets = [
        PlayerDetectionContract(
            detection_id=f"d_{i}",
            job_id="j_bench",
            video_id="v_bench",
            match_id="m_bench",
            frame_index=i // 20,
            timestamp_ms=(i // 20) * 40.0,
            x1=100.0,
            y1=100.0,
            x2=150.0,
            y2=220.0,
            confidence=0.92,
        )
        for i in range(n_rows)
    ]

    with tempfile.TemporaryDirectory() as tmp:
        pq_path = Path(tmp) / "bench.parquet"
        t0 = time.perf_counter()
        _, count = write_contracts_parquet(dets, pq_path, chunk_size=5000)
        t_write = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        _ = compute_sha256(pq_path)
        t_sha = (time.perf_counter() - t1) * 1000.0

        t2 = time.perf_counter()
        read_back = read_contracts_parquet(pq_path, PlayerDetectionContract)
        t_read = (time.perf_counter() - t2) * 1000.0

        size_kb = pq_path.stat().st_size / 1024.0
        print(
            f"Parquet ({count} rows, Zstd): write={t_write:.1f}ms, read={t_read:.1f}ms, "
            f"sha256={t_sha:.1f}ms, size={size_kb:.1f}KB"
        )
        assert len(read_back) == n_rows

    engine = create_engine("sqlite:///:memory:")
    Phase17Base.metadata.create_all(engine)
    now = datetime.now(timezone.utc)
    t3 = time.perf_counter()
    with Session(engine) as session:
        session.add(MatchORM(match_id="m1", competition="ISL", season="2025", match_date=date(2025, 11, 1)))
        session.add(VideoORM(video_id="v1", match_id="m1", sha256="a" * 64, storage_uri="/v1.mp4", fps=25.0, width=1920, height=1080, frame_count=1000))
        for k in range(100):
            session.add(ProcessingJobORM(job_id=f"j_{k}", video_id="v1", match_id="m1", status="COMPLETED", config_json="{}", provenance_json="{}", started_at=now, ended_at=now))
        session.commit()
    t_db = (time.perf_counter() - t3) * 1000.0
    print(f"SQLite insert (100 jobs): {t_db:.1f}ms")


if __name__ == "__main__":
    main()
