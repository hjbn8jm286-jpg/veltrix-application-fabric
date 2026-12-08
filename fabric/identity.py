from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass


@dataclass(frozen=True)
class Identity:
    """Host-bridge stand-in for V-ID style stable IDs. Not a Native V-ID service."""

    subject_id: str
    kind: str
    public_token: str


class IdentityService:
    def __init__(self, master_secret: bytes | None = None) -> None:
        self._secret = master_secret or secrets.token_bytes(32)

    def mint(self, kind: str, stable_name: str) -> Identity:
        digest = hmac.new(
            self._secret,
            f"{kind}:{stable_name}".encode(),
            hashlib.sha256,
        ).hexdigest()
        subject_id = f"vid:fabric:{kind}:{digest[:24]}"
        token = hmac.new(self._secret, subject_id.encode(), hashlib.sha256).hexdigest()
        return Identity(subject_id=subject_id, kind=kind, public_token=token)

    def verify(self, identity: Identity) -> bool:
        expected = hmac.new(
            self._secret, identity.subject_id.encode(), hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, identity.public_token)

    def sign_manifest(self, body: bytes, developer: str) -> str:
        return hmac.new(
            self._secret, body + developer.encode(), hashlib.sha256
        ).hexdigest()

    def verify_signature(self, body: bytes, developer: str, signature: str) -> bool:
        expected = self.sign_manifest(body, developer)
        return hmac.compare_digest(expected, signature)

    def permission_mac_key(self) -> bytes:
        """Derived key for signing host permission snapshots (not Native V-ID)."""
        return hmac.new(self._secret, b"fabric:permission-snapshot:v1", hashlib.sha256).digest()
