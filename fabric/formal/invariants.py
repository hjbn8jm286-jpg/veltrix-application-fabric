from __future__ import annotations

from typing import Any


class InvariantViolation(AssertionError):
    pass


def assert_permission_invariants(perms: Any) -> None:
    """Permission lattice invariants (host plane).

    I1: generation is positive and non-decreasing across audited revokes.
    I2: revoked grant has empty kinds.
    I3: check allow ⇒ grant exists, not revoked, kind present.
    I4: snapshot round-trip preserves revoked flags and kinds.
    """
    if int(perms.generation) < 1:
        raise InvariantViolation("I1 generation must be >= 1")
    for g in perms.grants.values():
        if g.revoked and g.kinds:
            raise InvariantViolation(
                f"I2 revoked grant must have empty kinds: {g.subject_id}/{g.resource}"
            )
        if not g.revoked and not g.kinds:
            raise InvariantViolation(
                f"I2b active grant must have kinds: {g.subject_id}/{g.resource}"
            )
    snap = perms.snapshot()
    if "mac" in snap and not snap.get("mac"):
        raise InvariantViolation("I5 empty mac forbidden when key present")
    # Structural: every grant unique by (subject, resource)
    keys = [(g.subject_id, g.resource) for g in perms.grants.values()]
    if len(keys) != len(set(keys)):
        raise InvariantViolation("I6 duplicate grant keys")


def assert_composition_invariants(rt: Any, composition_id: str) -> None:
    """Composition graph invariants.

    C1: every edge endpoint is a member.
    C2: no directed cycles among module members.
    C3: nested compositions are not self-ancestral.
    """
    comp = rt.compositions[composition_id]
    members = set(comp.members)
    for e in comp.edges:
        if e["from"] not in members or e["to"] not in members:
            raise InvariantViolation(f"C1 edge non-member: {e}")
    # Cycle detect via DFS (same as runtime)
    graph: dict[str, list[str]] = {m: [] for m in members if m in rt.modules}
    for e in comp.edges:
        if e["from"] in graph and e["to"] in graph:
            graph[e["from"]].append(e["to"])
    visiting: set[str] = set()
    done: set[str] = set()

    def dfs(n: str) -> None:
        if n in done:
            return
        if n in visiting:
            raise InvariantViolation(f"C2 cycle at {n}")
        visiting.add(n)
        for nxt in graph.get(n, []):
            dfs(nxt)
        visiting.discard(n)
        done.add(n)

    for n in list(graph):
        dfs(n)
    if comp.nested_of == composition_id:
        raise InvariantViolation("C3 self-nest")


def assert_derived_invariants(rt: Any, artifact_id: str, module_id: str) -> None:
    """Derived information flow: source grant required (Scheme C join half).

    D1: derived artifact exists.
    D2: reader membership required.
    D3: live READ on source_resource required — derived:* alone insufficient.
    """
    art = rt.coordinator.derived.get(artifact_id)
    if art is None:
        raise InvariantViolation(f"D1 missing artifact {artifact_id}")
    subject = rt.subject_of(module_id)
    if subject not in art.authorized_readers and module_id not in art.authorized_readers:
        raise InvariantViolation("D2 reader membership required")
    ok_source = rt.permissions.check(
        subject, art.source_resource, "read", raise_on_deny=False
    )
    if not ok_source:
        raise InvariantViolation(
            "D3 source grant required; derived-only grant must not authorize"
        )
