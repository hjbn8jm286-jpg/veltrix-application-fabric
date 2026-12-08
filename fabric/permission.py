from __future__ import annotations

import hashlib
import hmac
import json
import threading
from dataclasses import dataclass, field
from typing import Any, Callable

from .errors import PermissionDenied, StateError
from .types import PermissionKind


@dataclass
class Grant:
    subject_id: str
    resource: str
    kinds: set[str]
    generation: int
    revoked: bool = False


MacFn = Callable[[bytes], str]
VerifyFn = Callable[[bytes, str], bool]


@dataclass
class PermissionService:
    """Host-bridge capability gate with revoke-on-subsequent-check.

    MAXIMA hardening:
    - RLock for concurrent grant/check/revoke
    - Optional HMAC over snapshots (anti-tamper / anti-resurrection via forged JSON)
    - Revocation tombstones: restore cannot clear a newer in-memory revoke
    """

    generation: int = 1
    grants: dict[tuple[str, str], Grant] = field(default_factory=dict)
    audit: list[dict[str, str]] = field(default_factory=list)
    # (subject, resource) -> generation at which revoke became effective
    tombstones: dict[tuple[str, str], int] = field(default_factory=dict)
    _lock: threading.RLock = field(default_factory=threading.RLock, repr=False)

    def grant(self, subject_id: str, resource: str, kinds: list[str] | set[str]) -> Grant:
        with self._lock:
            key = (subject_id, resource)
            existing = self.grants.get(key)
            if existing and not existing.revoked:
                existing.kinds |= set(kinds)
                self.audit.append(
                    {
                        "event": "grant_extend",
                        "subject": subject_id,
                        "resource": resource,
                    }
                )
                return existing
            g = Grant(
                subject_id=subject_id,
                resource=resource,
                kinds=set(kinds),
                generation=self.generation,
            )
            self.grants[key] = g
            # Re-grant after revoke clears tombstone only via explicit new grant
            # at current generation (lawful re-authorization).
            self.tombstones.pop(key, None)
            self.audit.append(
                {"event": "grant", "subject": subject_id, "resource": resource}
            )
            return g

    def revoke(self, subject_id: str, resource: str) -> None:
        with self._lock:
            key = (subject_id, resource)
            g = self.grants.get(key)
            if g is None:
                g = Grant(
                    subject_id=subject_id,
                    resource=resource,
                    kinds=set(),
                    generation=self.generation,
                    revoked=True,
                )
                self.grants[key] = g
            else:
                g.revoked = True
                g.kinds.clear()
                g.generation = self.generation
            self.tombstones[key] = self.generation
            self.generation += 1
            self.audit.append(
                {"event": "revoke", "subject": subject_id, "resource": resource}
            )

    def check(
        self,
        subject_id: str,
        resource: str,
        kind: PermissionKind | str,
        *,
        raise_on_deny: bool = True,
    ) -> bool:
        with self._lock:
            kind_s = kind.value if isinstance(kind, PermissionKind) else str(kind)
            g = self.grants.get((subject_id, resource))
            ok = bool(g and not g.revoked and kind_s in g.kinds)
            self.audit.append(
                {
                    "event": "check",
                    "subject": subject_id,
                    "resource": resource,
                    "kind": kind_s,
                    "result": "allow" if ok else "deny",
                }
            )
            if not ok and raise_on_deny:
                raise PermissionDenied(
                    f"{subject_id} denied {kind_s} on {resource}"
                )
            return ok

    def snapshot(self, *, mac_fn: MacFn | None = None) -> dict[str, Any]:
        with self._lock:
            body: dict[str, Any] = {
                "generation": self.generation,
                "grants": [
                    {
                        "subject_id": g.subject_id,
                        "resource": g.resource,
                        "kinds": sorted(g.kinds),
                        "generation": g.generation,
                        "revoked": g.revoked,
                    }
                    for g in self.grants.values()
                ],
                "tombstones": [
                    {
                        "subject_id": s,
                        "resource": r,
                        "generation": gen,
                    }
                    for (s, r), gen in sorted(self.tombstones.items())
                ],
            }
            if mac_fn is not None:
                payload = _canonical(body)
                body["mac"] = mac_fn(payload)
            return body

    def restore(
        self,
        data: dict[str, Any],
        *,
        verify_fn: VerifyFn | None = None,
        require_mac: bool = False,
    ) -> None:
        with self._lock:
            if require_mac or verify_fn is not None:
                mac = data.get("mac")
                if not mac:
                    raise StateError("permission snapshot missing mac")
                body = {
                    "generation": data.get("generation", 1),
                    "grants": data.get("grants", []),
                    "tombstones": data.get("tombstones", []),
                }
                payload = _canonical(body)
                if verify_fn is None or not verify_fn(payload, str(mac)):
                    raise StateError("permission snapshot mac verification failed")

            incoming_gen = int(data.get("generation", 1))
            # Merge tombstones: never lose a newer local revoke to an older snapshot.
            merged_tombstones = dict(self.tombstones)
            for item in data.get("tombstones", []):
                key = (item["subject_id"], item["resource"])
                gen = int(item.get("generation", 1))
                merged_tombstones[key] = max(merged_tombstones.get(key, 0), gen)

            new_grants: dict[tuple[str, str], Grant] = {}
            for item in data.get("grants", []):
                key = (item["subject_id"], item["resource"])
                revoked = bool(item.get("revoked", False))
                kinds = set(item.get("kinds", []))
                gen = int(item.get("generation", 1))
                # Tombstone wins: cannot resurrect via forged/older snapshot.
                tomb_gen = merged_tombstones.get(key)
                if tomb_gen is not None and not revoked:
                    if gen <= tomb_gen:
                        revoked = True
                        kinds = set()
                g = Grant(
                    subject_id=item["subject_id"],
                    resource=item["resource"],
                    kinds=kinds,
                    generation=gen,
                    revoked=revoked,
                )
                if g.revoked:
                    g.kinds.clear()
                    merged_tombstones[key] = max(merged_tombstones.get(key, 0), g.generation)
                new_grants[key] = g

            self.generation = max(self.generation, incoming_gen)
            self.grants = new_grants
            self.tombstones = merged_tombstones
            self.audit.append({"event": "restore", "generation": str(self.generation)})


def mac_with_secret(secret: bytes) -> MacFn:
    def _mac(payload: bytes) -> str:
        return hmac.new(secret, payload, hashlib.sha256).hexdigest()

    return _mac


def verify_with_secret(secret: bytes) -> VerifyFn:
    def _verify(payload: bytes, mac: str) -> bool:
        expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, mac)

    return _verify


def _canonical(body: dict[str, Any]) -> bytes:
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
