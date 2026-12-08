from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PermissionTerm:
    """Lattice element: subject × resource × kinds × optional conditions."""

    subject: str
    resource: str
    kinds: frozenset[str]
    conditions: frozenset[str] = field(default_factory=frozenset)
    temporary: bool = False
    delegated_from: str | None = None


def compose_intersect(a: PermissionTerm, b: PermissionTerm) -> PermissionTerm | None:
    """Join of two grants for the same subject/resource = kind intersection.

    Modules joining a composition must not inherit peer kinds via union.
    """
    if a.subject != b.subject or a.resource != b.resource:
        return None
    kinds = a.kinds & b.kinds
    if not kinds:
        return None
    return PermissionTerm(
        subject=a.subject,
        resource=a.resource,
        kinds=kinds,
        conditions=a.conditions | b.conditions,
        temporary=a.temporary or b.temporary,
        delegated_from=a.delegated_from or b.delegated_from,
    )


def shrink(term: PermissionTerm, remove_kinds: set[str]) -> PermissionTerm | None:
    kinds = term.kinds - frozenset(remove_kinds)
    if not kinds:
        return None
    return PermissionTerm(
        subject=term.subject,
        resource=term.resource,
        kinds=kinds,
        conditions=term.conditions,
        temporary=term.temporary,
        delegated_from=term.delegated_from,
    )


def no_expansion(before: set[str], after: set[str]) -> bool:
    """Invariant: composition must not expand effective kinds for a subject/resource."""
    return after <= before


def derived_requires_all_sources(
    source_allows: list[bool],
) -> bool:
    """Multi-source derived object: all necessary source grants required."""
    return bool(source_allows) and all(source_allows)
