"""Source rights registry and footage inventory schemas (M1)."""

from __future__ import annotations

import json
from datetime import date
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, field_validator, model_validator

from phaselab.video.probe import VideoStreamMetadata


class PermissionStatus(str, Enum):
    """Granular permission state for a specific usage right."""

    ALLOWED = "ALLOWED"
    DENIED = "DENIED"
    PENDING_REVIEW = "PENDING_REVIEW"
    RESTRICTED = "RESTRICTED"


class ApprovalStatus(str, Enum):
    """Overall governance approval state for a source or footage item."""

    APPROVED = "APPROVED"
    PENDING_REVIEW = "PENDING_REVIEW"
    BLOCKED = "BLOCKED"
    EXPIRED = "EXPIRED"


class SourceRightsRecord(BaseModel):
    """Governance record for a video/dataset source and its legal permissions."""

    source_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source_url_or_ref: str = Field(min_length=1)
    rights_holder: str = Field(min_length=1)
    license_type: str = Field(min_length=1)
    research_permission: PermissionStatus = PermissionStatus.PENDING_REVIEW
    commercial_permission: PermissionStatus = PermissionStatus.PENDING_REVIEW
    derivative_permission: PermissionStatus = PermissionStatus.PENDING_REVIEW
    redistribution_permission: PermissionStatus = PermissionStatus.PENDING_REVIEW
    territory: str = "UNSPECIFIED"
    expiry_date: date | None = None
    evidence_ref: str = Field(min_length=1)
    approval_status: ApprovalStatus = ApprovalStatus.PENDING_REVIEW
    restrictions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _enforce_approval_rules(self) -> SourceRightsRecord:
        if self.approval_status == ApprovalStatus.APPROVED:
            if self.research_permission != PermissionStatus.ALLOWED:
                raise ValueError(
                    "Approved source must explicitly have research_permission=ALLOWED."
                )
        return self

    def is_authorized_for_research(self, as_of: date | None = None) -> bool:
        """Return True only when the source is explicitly approved and not expired."""
        if self.approval_status != ApprovalStatus.APPROVED:
            return False
        if self.research_permission != PermissionStatus.ALLOWED:
            return False
        if self.expiry_date is not None:
            check_date = as_of or date.today()
            if check_date > self.expiry_date:
                return False
        return True


class FootageInventoryRecord(BaseModel):
    """Inventory record for a single raw video asset."""

    footage_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    relative_path: str = Field(min_length=1)
    sha256: str = Field(min_length=64, max_length=64)
    file_size_bytes: int = Field(gt=0)
    stream_metadata: VideoStreamMetadata

    @field_validator("sha256")
    @classmethod
    def _validate_sha256_hex(cls, value: str) -> str:
        normalized = value.strip().lower()
        if len(normalized) != 64 or any(c not in "0123456789abcdef" for c in normalized):
            raise ValueError("sha256 must be a 64-character hexadecimal string.")
        return normalized


class SourceRightsRegistry(BaseModel):
    """Collection of source rights records with JSON persistence."""

    schema_version: str = "1.0.0"
    sources: dict[str, SourceRightsRecord] = Field(default_factory=dict)

    def register(self, record: SourceRightsRecord) -> None:
        self.sources[record.source_id] = record

    def is_source_authorized(self, source_id: str, as_of: date | None = None) -> bool:
        record = self.sources.get(source_id)
        if record is None:
            return False
        return record.is_authorized_for_research(as_of=as_of)

    def save_json(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.model_dump_json(indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> SourceRightsRegistry:
        return cls.model_validate_json(Path(path).read_text(encoding="utf-8"))


class FootageInventory(BaseModel):
    """Collection of footage inventory records with JSONL persistence."""

    schema_version: str = "1.0.0"
    items: list[FootageInventoryRecord] = Field(default_factory=list)

    def save_jsonl(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        lines = [item.model_dump_json() for item in self.items]
        target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    @classmethod
    def load_jsonl(cls, path: str | Path) -> FootageInventory:
        raw_lines = Path(path).read_text(encoding="utf-8").splitlines()
        items = [
            FootageInventoryRecord.model_validate(json.loads(line))
            for line in raw_lines
            if line.strip()
        ]
        return cls(items=items)
