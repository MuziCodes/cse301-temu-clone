"""Password hashing and HMAC-SHA256 session token utilities (Lab 6)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from typing import Any

_PBKDF2_ITERATIONS = 120_000
_SESSION_ENV_VAR = "TEMU_SESSION_SECRET"


def hash_password(
    raw_value: str,
    salt: str | None = None,
) -> tuple[str, str]:
    """Hash a credential using PBKDF2-HMAC-SHA256.

    Args:
        raw_value: Plaintext credential to hash.
        salt: Optional hex salt; generated via ``secrets.token_hex`` if None.

    Returns:
        Tuple of ``(digest_hex, salt)``.
    """
    actual_salt = salt if salt is not None else secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        raw_value.encode("utf-8"),
        actual_salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return digest, actual_salt


def verify_password(
    raw_value: str,
    salt: str,
    expected_digest: str,
) -> bool:
    """Verify a plaintext credential against a stored PBKDF2-HMAC-SHA256 hash.
    """
    computed_digest, _ = hash_password(raw_value, salt=salt)
    return hmac.compare_digest(computed_digest, expected_digest)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(f"{encoded}{padding}".encode("ascii"))


class TokenService:
    """Stateless HMAC-SHA256 bearer token issuer and verifier with revocation.
    """

    def __init__(
        self,
        signing_key: str | None = None,
        ttl_seconds: int = 86_400,
    ) -> None:
        """Initialize the TokenService from an explicit/env key or CSPRNG."""
        resolved_key = (
            signing_key
            or os.environ.get(_SESSION_ENV_VAR)
            or secrets.token_urlsafe(32)
        )
        self._key_bytes: bytes = resolved_key.encode("utf-8")
        self._ttl_seconds: int = ttl_seconds
        self._revoked_jtis: set[str] = set()
        self._lock = threading.Lock()

    def create_token(
        self,
        user_id: str,
        email: str,
        role: str,
    ) -> str:
        """Create a signed bearer token containing user identity claims."""
        now = int(time.time())
        payload: dict[str, Any] = {
            "sub": user_id,
            "email": email,
            "role": role,
            "iat": now,
            "exp": now + self._ttl_seconds,
            "jti": secrets.token_hex(12),
        }
        payload_bytes = json.dumps(
            payload, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
        payload_b64 = _b64url_encode(payload_bytes)
        sig = hmac.new(
            self._key_bytes, payload_b64.encode("ascii"), hashlib.sha256
        ).digest()
        sig_b64 = _b64url_encode(sig)
        return f"{payload_b64}.{sig_b64}"

    def verify_token(self, token_value: str) -> dict[str, Any] | None:
        """Verify token signature, expiry, and revocation status."""
        if not token_value or "." not in token_value:
            return None
        payload_b64, sig_b64 = token_value.split(".", 1)
        expected_sig = hmac.new(
            self._key_bytes, payload_b64.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(sig_b64, _b64url_encode(expected_sig)):
            return None

        try:
            claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

        if not isinstance(claims, dict):
            return None
        exp = claims.get("exp")
        if not isinstance(exp, int) or exp < int(time.time()):
            return None

        jti = claims.get("jti")
        with self._lock:
            if isinstance(jti, str) and jti in self._revoked_jtis:
                return None
        return {str(k): v for k, v in claims.items()}

    def revoke_token(self, token_value: str) -> None:
        """Mark a valid token's JTI as revoked."""
        claims = self.verify_token(token_value)
        if claims is None:
            return
        jti = claims.get("jti")
        if isinstance(jti, str):
            with self._lock:
                self._revoked_jtis.add(jti)
