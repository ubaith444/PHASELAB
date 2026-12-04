"""Phase 9.5 & 9.7: Customer Onboarding and Scoped Partner API Keys."""

from __future__ import annotations

import hashlib
import secrets
import uuid

from pydantic import BaseModel, Field


class OnboardingState(BaseModel):
    org_id: str
    email_verified: bool = False
    squad_configured: bool = False
    subscription_selected: bool = False
    is_active: bool = False


class PartnerAPIKey(BaseModel):
    key_id: str
    org_id: str
    key_hash: str
    scopes: set[str] = Field(default_factory=set)


class PartnerKeyManager:
    def __init__(self) -> None:
        self._keys: dict[str, PartnerAPIKey] = {}

    def issue_key(self, org_id: str, scopes: set[str]) -> tuple[str, PartnerAPIKey]:
        raw = f"plk_{secrets.token_urlsafe(24)}"
        khash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        rec = PartnerAPIKey(key_id=f"kid_{uuid.uuid4().hex[:8]}", org_id=org_id, key_hash=khash, scopes=scopes)
        self._keys[khash] = rec
        return raw, rec

    def verify_key(self, raw_key: str, required_scope: str) -> PartnerAPIKey | None:
        khash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        rec = self._keys.get(khash)
        if rec is None or required_scope not in rec.scopes:
            return None
        return rec
