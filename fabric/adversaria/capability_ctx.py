from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class CapabilityToken:
    """Bound capability — not transferable across compositions."""

    token_id: str
    subject_id: str
    module_id: str
    composition_id: str
    workspace_id: str
    resource: str
    operations: frozenset[str]
    generation: int
    expires_at: float
    mac: str


def bind_capability(
    *,
    secret: bytes,
    subject_id: str,
    module_id: str,
    composition_id: str,
    workspace_id: str,
    resource: str,
    operations: set[str],
    generation: int,
    ttl_s: float = 60.0,
    now: float | None = None,
) -> CapabilityToken:
    now = time.time() if now is None else now
    expires = now + ttl_s
    body = (
        f"{subject_id}|{module_id}|{composition_id}|{workspace_id}|"
        f"{resource}|{','.join(sorted(operations))}|{generation}|{expires:.6f}"
    )
    mac = hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()
    tid = mac[:24]
    return CapabilityToken(
        token_id=tid,
        subject_id=subject_id,
        module_id=module_id,
        composition_id=composition_id,
        workspace_id=workspace_id,
        resource=resource,
        operations=frozenset(operations),
        generation=generation,
        expires_at=expires,
        mac=mac,
    )


def verify_capability(
    token: CapabilityToken,
    *,
    secret: bytes,
    subject_id: str,
    module_id: str,
    composition_id: str,
    workspace_id: str,
    resource: str,
    operation: str,
    generation: int,
    now: float | None = None,
) -> bool:
    now = time.time() if now is None else now
    if now > token.expires_at:
        return False
    if token.generation != generation:
        return False
    if operation not in token.operations:
        return False
    if (
        token.subject_id != subject_id
        or token.module_id != module_id
        or token.composition_id != composition_id
        or token.workspace_id != workspace_id
        or token.resource != resource
    ):
        return False
    body = (
        f"{token.subject_id}|{token.module_id}|{token.composition_id}|{token.workspace_id}|"
        f"{token.resource}|{','.join(sorted(token.operations))}|{token.generation}|"
        f"{token.expires_at:.6f}"
    )
    expected = hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, token.mac)


def reuse_forbidden(
    token: CapabilityToken,
    *,
    other_composition_id: str,
) -> bool:
    """True if attempting to use token in another composition (must deny)."""
    return token.composition_id != other_composition_id
