from __future__ import annotations

"""Isolation-only mutants for negative testing. NEVER import into product paths."""

from typing import Callable

from fabric.probatio.authority import AuthContext, DualPlaneDecision


def mutant_union_decide(ctx: AuthContext) -> DualPlaneDecision:
    """AF mutant: Host∨Prisma enlarge — must be caught by tests."""
    if not ctx.subject_authenticated or ctx.revoked or ctx.expired:
        return DualPlaneDecision(False, "mutant_early_deny")
    if ctx.host_allows or ctx.prisma_allows is True:
        return DualPlaneDecision(True, "MUTANT_UNION_ALLOW")
    return DualPlaneDecision(False, "mutant_deny")


def mutant_skip_source_check(ok_source: bool, ok_art: bool) -> bool:
    """AF-SEC-01 class mutant."""
    return ok_art


def mutant_ignore_composition_id(token_comp: str, call_comp: str) -> bool:
    """Accept capability regardless of composition — must fail tests."""
    return True


MUTANTS: dict[str, Callable] = {
    "union_decide": mutant_union_decide,
    "skip_source": mutant_skip_source_check,
    "ignore_composition": mutant_ignore_composition_id,
}
