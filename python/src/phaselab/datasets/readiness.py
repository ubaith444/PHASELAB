"""Dataset readiness validation for Phase 1.3.0 (Chennaiyin FC ISL ball detection)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SUPPORTED_VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
    ".m4v",
    ".ts",
}

MANIFEST_FIELDS = [
    "video_id",
    "match_id",
    "competition",
    "season",
    "home_team",
    "away_team",
    "match_date",
    "source",
    "licence",
    "usage_permission",
    "file_path",
    "sha256",
    "file_size",
    "duration",
    "width",
    "height",
    "codec",
    "fps",
    "timebase",
    "timestamp_status",
    "validation_status",
]


@dataclass
class VideoManifestRecord:
    """Single video entry in datasets/ball_detection/manifests/videos.jsonl."""

    video_id: str
    match_id: str
    competition: str
    season: str
    home_team: str
    away_team: str
    match_date: str | None
    source: str
    licence: str
    usage_permission: str
    file_path: str
    sha256: str
    file_size: int
    duration: float | None
    width: int | None
    height: int | None
    codec: str | None
    fps: float | None
    timebase: str | None
    timestamp_status: str
    validation_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest for a file without loading it all into memory."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def discover_videos(
    datasets_root: Path,
    extensions: Iterable[str] = SUPPORTED_VIDEO_EXTENSIONS,
) -> list[Path]:
    """Recursively discover supported video files under datasets_root."""
    if not datasets_root.exists():
        return []
    ext_set = {ext.lower() for ext in extensions}
    return sorted(
        p for p in datasets_root.rglob("*") if p.is_file() and p.suffix.lower() in ext_set
    )


def _parse_fraction(value: str | None) -> float | None:
    if not value or value in {"0/0", "N/A"}:
        return None
    if "/" in value:
        num_str, den_str = value.split("/", 1)
        try:
            num = float(num_str)
            den = float(den_str)
            return round(num / den, 4) if den != 0 else None
        except ValueError:
            return None
    try:
        return round(float(value), 4)
    except ValueError:
        return None


def probe_video_ffprobe(file_path: Path) -> dict[str, Any]:
    """Run ffprobe on a video file and return parsed stream/format metadata."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-select_streams",
        "v:0",
        "-of",
        "json",
        str(file_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {"readable": False, "error": proc.stderr.strip() or "ffprobe failed"}

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return {"readable": False, "error": f"invalid ffprobe json: {exc}"}

    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    if not streams:
        return {"readable": False, "error": "no video stream found"}

    stream = streams[0]
    duration_raw = stream.get("duration") or fmt.get("duration")
    try:
        duration = round(float(duration_raw), 4) if duration_raw is not None else None
    except ValueError:
        duration = None

    fps = _parse_fraction(stream.get("avg_frame_rate")) or _parse_fraction(
        stream.get("r_frame_rate")
    )
    timebase = stream.get("time_base")
    start_pts = stream.get("start_pts")
    start_time = stream.get("start_time")
    if start_pts is not None or start_time is not None:
        timestamp_status = "available"
    else:
        timestamp_status = "unavailable"

    return {
        "readable": True,
        "duration": duration,
        "width": stream.get("width"),
        "height": stream.get("height"),
        "codec": stream.get("codec_name"),
        "fps": fps,
        "timebase": timebase,
        "timestamp_status": timestamp_status,
    }


def validate_dataset_readiness(
    datasets_root: Path,
    repo_root: Path | None = None,
    metadata_overrides: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Scan datasets_root, validate videos, detect duplicates, and compute readiness."""
    root = repo_root or datasets_root.parent
    overrides = metadata_overrides or {}
    video_paths = discover_videos(datasets_root)

    records: list[VideoManifestRecord] = []
    seen_hashes: dict[str, str] = {}
    duplicates: list[dict[str, str]] = []
    corrupted: list[str] = []
    unverified_licensing: list[str] = []
    eligible_count = 0

    for path in video_paths:
        rel_path = path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
        sha256 = compute_sha256(path)
        file_size = path.stat().st_size
        video_id = f"vid_{sha256[:12]}"

        meta = overrides.get(rel_path, {})
        licence = str(meta.get("licence", "unverified"))
        usage_permission = str(meta.get("usage_permission", "unverified"))

        probe = probe_video_ffprobe(path)
        is_duplicate = sha256 in seen_hashes
        if is_duplicate:
            duplicates.append({"file_path": rel_path, "duplicate_of": seen_hashes[sha256], "sha256": sha256})
        else:
            seen_hashes[sha256] = rel_path

        if not probe.get("readable"):
            validation_status = "corrupted"
            corrupted.append(rel_path)
        elif is_duplicate:
            validation_status = "duplicate"
        else:
            validation_status = "verified"
            eligible_count += 1
            if usage_permission != "ml_training_permitted" or licence in {"unverified", "unknown", ""}:
                unverified_licensing.append(rel_path)

        records.append(
            VideoManifestRecord(
                video_id=video_id,
                match_id=str(meta.get("match_id", "unknown")),
                competition=str(meta.get("competition", "Indian Super League")),
                season=str(meta.get("season", "unknown")),
                home_team=str(meta.get("home_team", "unknown")),
                away_team=str(meta.get("away_team", "unknown")),
                match_date=meta.get("match_date"),
                source=str(meta.get("source", "unknown")),
                licence=licence,
                usage_permission=usage_permission,
                file_path=rel_path,
                sha256=sha256,
                file_size=file_size,
                duration=probe.get("duration"),
                width=probe.get("width"),
                height=probe.get("height"),
                codec=probe.get("codec"),
                fps=probe.get("fps"),
                timebase=probe.get("timebase"),
                timestamp_status=str(probe.get("timestamp_status", "unknown")),
                validation_status=validation_status,
            )
        )

    readiness_status = "READY" if eligible_count > 0 else "BLOCKED"
    blockers: list[str] = []
    if len(video_paths) == 0:
        blockers.append("No video files found in datasets/.")
    if eligible_count == 0:
        blockers.append("No readable non-duplicate videos passed technical validation.")
    if corrupted:
        blockers.append(f"{len(corrupted)} corrupted or unreadable video(s) detected.")

    return {
        "status": readiness_status,
        "total_discovered": len(video_paths),
        "eligible_count": eligible_count,
        "corrupted_count": len(corrupted),
        "duplicate_count": len(duplicates),
        "unverified_license_count": len(unverified_licensing),
        "duplicates": duplicates,
        "blockers": blockers,
        "records": records,
    }


def write_manifests(
    result: dict[str, Any],
    videos_jsonl_path: Path,
    versions_json_path: Path,
    version: str = "1.3.0",
) -> None:
    """Write videos.jsonl and dataset_versions.json manifests."""
    videos_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with videos_jsonl_path.open("w", encoding="utf-8") as handle:
        for record in result["records"]:
            handle.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")

    versions_payload = {
        "schema_version": "1.3.0",
        "current_version": version,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "versions": [
            {
                "version": version,
                "status": result["status"],
                "club": "Chennaiyin FC",
                "competition": "Indian Super League",
                "total_discovered": result["total_discovered"],
                "eligible_count": result["eligible_count"],
                "corrupted_count": result["corrupted_count"],
                "duplicate_count": result["duplicate_count"],
                "unverified_license_count": result["unverified_license_count"],
                "blockers": result["blockers"],
                "manifest_file": "videos.jsonl",
            }
        ],
    }
    versions_json_path.parent.mkdir(parents=True, exist_ok=True)
    versions_json_path.write_text(
        json.dumps(versions_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
