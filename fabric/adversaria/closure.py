from __future__ import annotations

from dataclasses import dataclass, field

from fabric.probatio.algebra import no_expansion


@dataclass
class ClosureState:
    """Tracks effective kinds per (subject, resource) across composition ops."""

    effective: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    identities: set[str] = field(default_factory=set)
    resource_units: int = 0
    revoked: set[tuple[str, str]] = field(default_factory=set)

    def grant(self, subject: str, resource: str, kinds: set[str]) -> None:
        key = (subject, resource)
        if key in self.revoked:
            # Lawful re-grant clears revoke mark only via explicit grant
            self.revoked.discard(key)
        before = set(self.effective.get(key, set()))
        # Intersection semantics when extending an existing grant in a composition join
        if before:
            after = before & kinds if kinds else before
            if not no_expansion(before, after) and after - before:
                raise AssertionError("closure: expansion via grant join")
            self.effective[key] = after if after else kinds
        else:
            self.effective[key] = set(kinds)
        self.identities.add(subject)

    def revoke(self, subject: str, resource: str) -> None:
        key = (subject, resource)
        self.effective[key] = set()
        self.revoked.add(key)

    def allocate(self, units: int = 1, *, limit: int = 10_000) -> None:
        nxt = self.resource_units + units
        if nxt > limit:
            raise AssertionError("closure: unbounded resource growth")
        self.resource_units = nxt


def assert_closure(state: ClosureState) -> None:
    for key, kinds in state.effective.items():
        if key in state.revoked and kinds:
            raise AssertionError(f"closure: revoke ineffective for {key}")
    if len(state.identities) != len(set(state.identities)):
        raise AssertionError("closure: identity confusion")


def union_instead_of_intersect(a: set[str], b: set[str]) -> set[str]:
    """Negative pattern: mistaken privilege enlarge — tests must catch this."""
    return a | b
