from __future__ import annotations

from dataclasses import dataclass, field

from .errors import PermissionDenied
from .types import PermissionKind


@dataclass
class Grant:
    subject_id: str
    resource: str
    kinds: set[str]
    generation: int
    revoked: bool = False


@dataclass
class PermissionService:
    """Host-bridge capability gate. Revoke is enforced on subsequent checks."""

    generation: int = 1
    grants: dict[tuple[str, str], Grant] = field(default_factory=dict)
    audit: list[dict[str, str]] = field(default_factory=list)

    def grant(self, subject_id: str, resource: str, kinds: list[str] | set[str]) -> Grant:
        key = (subject_id, resource)
        existing = self.grants.get(key)
        if existing and not existing.revoked:
            existing.kinds |= set(kinds)
            self.audit.append(
                {"event": "grant_extend", "subject": subject_id, "resource": resource}
            )
            return existing
        g = Grant(
            subject_id=subject_id,
            resource=resource,
            kinds=set(kinds),
            generation=self.generation,
        )
        self.grants[key] = g
        self.audit.append(
            {"event": "grant", "subject": subject_id, "resource": resource}
        )
        return g

    def revoke(self, subject_id: str, resource: str) -> None:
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

    def snapshot(self) -> dict:
        return {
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
        }

    def restore(self, data: dict) -> None:
        self.generation = int(data.get("generation", 1))
        self.grants.clear()
        for item in data.get("grants", []):
            g = Grant(
                subject_id=item["subject_id"],
                resource=item["resource"],
                kinds=set(item.get("kinds", [])),
                generation=int(item.get("generation", 1)),
                revoked=bool(item.get("revoked", False)),
            )
            self.grants[(g.subject_id, g.resource)] = g
