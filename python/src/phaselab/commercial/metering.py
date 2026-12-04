"""Phase 9.6: Tenant-scoped Usage Metering and Quota Enforcement."""

from __future__ import annotations

from collections import defaultdict


class UsageMeter:
    def __init__(self) -> None:
        self._usage: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))

    def record_usage(self, org_id: str, metric: str, amount: float = 1.0) -> float:
        self._usage[org_id][metric] += amount
        return self._usage[org_id][metric]

    def get_usage(self, org_id: str, metric: str) -> float:
        return self._usage[org_id][metric]

    def check_quota(self, org_id: str, metric: str, limit: float) -> bool:
        return self._usage[org_id][metric] < limit
