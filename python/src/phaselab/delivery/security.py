"""Phase 5.1: Production security — PBKDF2 passwords, HMAC-SHA256 JWTs, RBAC, rate limiting."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Container
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class Role(str, Enum):
    ADMIN = "ADMIN"
    ANALYST = "ANALYST"
    VIEWER = "VIEWER"


@dataclass(frozen=True)
class AuthUser:
    user_id: str
    org_id: str
    role: Role
    jti: str


def hash_password(password: str, salt: bytes | None = None) -> str:
    s = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s, 100_000)
    return f"{s.hex()}:{dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, dk_hex = stored.split(":", 1)
        s = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s, 100_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + pad)


def create_access_token(
    user_id: str,
    org_id: str,
    role: Role,
    secret: str,
    ttl_seconds: int = 3600,
) -> str:
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    now = int(time.time())
    payload_dict = {
        "sub": user_id,
        "org_id": org_id,
        "role": role.value,
        "jti": uuid.uuid4().hex,
        "iss": "phaselab",
        "aud": "phaselab-api",
        "typ": "access",
        "iat": now,
        "exp": now + ttl_seconds,
    }
    payload = _b64url_encode(json.dumps(payload_dict).encode("utf-8"))
    sig = hmac.new(secret.encode("utf-8"), f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"


def decode_access_token(
    token: str, secret: str, revoked_jtis: Container[str] | None = None
) -> AuthUser:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT")
    header_b64, payload_b64, sig_b64 = parts
    header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
    if header.get("alg") != "HS256":
        raise ValueError("Unsupported JWT algorithm")
    expected_sig = hmac.new(
        secret.encode("utf-8"), f"{header_b64}.{payload_b64}".encode("ascii"), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(_b64url_decode(sig_b64), expected_sig):
        raise ValueError("Invalid JWT signature")

    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    if payload.get("iss") != "phaselab" or payload.get("aud") != "phaselab-api" or payload.get("typ") != "access":
        raise ValueError("Invalid JWT claims")
    if int(payload.get("exp", 0)) < int(time.time()):
        raise ValueError("Token expired")
    jti = str(payload.get("jti", ""))
    if revoked_jtis and jti in revoked_jtis:
        raise ValueError("Token revoked")

    return AuthUser(
        user_id=str(payload["sub"]),
        org_id=str(payload["org_id"]),
        role=Role(payload["role"]),
        jti=jti,
    )


class RedisRevokedTokenStore:
    """Redis-backed shared JWT revocation store."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0", ttl_seconds: int = 3600) -> None:
        import redis

        self._client = redis.Redis.from_url(redis_url, decode_responses=True)
        self._ttl = ttl_seconds

    def add(self, jti: str) -> None:
        self._client.setex(f"phaselab:revoked:{jti}", self._ttl, "1")

    def __contains__(self, jti: object) -> bool:
        return bool(self._client.exists(f"phaselab:revoked:{jti}"))


class InMemoryRateLimiter:
    """Sliding-window per-key rate limiter."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        q = self._hits[key]
        while q and (now - q[0]) > self.window_seconds:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True


@dataclass
class AuditEntry:
    timestamp: str
    event: str
    user_id: str | None
    org_id: str | None
    detail: str


class SecurityAuditLog:
    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    def record(self, event: str, user_id: str | None, org_id: str | None, detail: str) -> None:
        self.entries.append(
            AuditEntry(
                timestamp=datetime.now(timezone.utc).isoformat(),
                event=event,
                user_id=user_id,
                org_id=org_id,
                detail=detail,
            )
        )
