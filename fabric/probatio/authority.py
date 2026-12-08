from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AuthContext:
    """Inputs to a dual-plane (Scheme C) authorization decision."""

    subject_authenticated: bool
    host_allows: bool
    prisma_allows: bool | None  # None = plane unavailable / unconfirmed
    capability_allows: bool
    in_composition_scope: bool
    dataflow_allows: bool
    revoked: bool
    expired: bool
    operation: str = "read"


@dataclass
class DualPlaneDecision:
    allowed: bool
    reason: str
    planes: dict[str, Any] = field(default_factory=dict)


def decide(ctx: AuthContext) -> DualPlaneDecision:
    """Scheme C: conjunction of necessary planes — never a union enlarge.

    Missing/unconfirmed Prisma plane ⇒ deny for protected ops (fail closed).
    Host∨Prisma enlarge is explicitly forbidden by using AND.
    """
    planes = {
        "subject_authenticated": ctx.subject_authenticated,
        "host_allows": ctx.host_allows,
        "prisma_allows": ctx.prisma_allows,
        "capability_allows": ctx.capability_allows,
        "in_composition_scope": ctx.in_composition_scope,
        "dataflow_allows": ctx.dataflow_allows,
        "revoked": ctx.revoked,
        "expired": ctx.expired,
    }
    if not ctx.subject_authenticated:
        return DualPlaneDecision(False, "unauthenticated", planes)
    if ctx.revoked:
        return DualPlaneDecision(False, "revoked", planes)
    if ctx.expired:
        return DualPlaneDecision(False, "expired", planes)
    if not ctx.in_composition_scope:
        return DualPlaneDecision(False, "outside_composition_scope", planes)
    if not ctx.capability_allows:
        return DualPlaneDecision(False, "capability_denied", planes)
    if not ctx.dataflow_allows:
        return DualPlaneDecision(False, "dataflow_denied", planes)
    if not ctx.host_allows:
        return DualPlaneDecision(False, "host_denied", planes)
    if ctx.prisma_allows is None:
        return DualPlaneDecision(False, "prisma_unconfirmed", planes)
    if ctx.prisma_allows is False:
        return DualPlaneDecision(False, "prisma_denied", planes)
    # Conjunction only — never Host∨Prisma.
    return DualPlaneDecision(True, "allow_dual_plane_join", planes)


def union_enlarge_forbidden(host: bool, prisma: bool) -> bool:
    """Detect forbidden privilege enlargement via OR of planes."""
    # If either alone would deny but OR would allow — that's enlarge when
    # the intended policy requires both. Return True iff OR > AND.
    both = host and prisma
    either = host or prisma
    return either and not both
