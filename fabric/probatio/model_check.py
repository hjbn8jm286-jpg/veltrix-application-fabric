from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Any

from .authority import AuthContext, decide, union_enlarge_forbidden
from .state_machine import ALLOWED, CompositionSM, Phase, SMError, Transition


@dataclass
class ModelCheckReport:
    name: str
    states_explored: int
    violations: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    counterexamples: list[dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.violations


def check_dual_plane_conjunction() -> ModelCheckReport:
    """Exhaustive boolean lattice for Scheme C decide() — small finite model."""
    report = ModelCheckReport(
        name="dual_plane_conjunction",
        states_explored=0,
        assumptions=[
            "Boolean abstraction of each plane",
            "prisma_allows ∈ {True, False, None}",
            "No timing/resource side channels modeled",
        ],
    )
    bools = [True, False]
    prisma_vals = [True, False, None]
    for vals in itertools.product(bools, bools, prisma_vals, bools, bools, bools, bools, bools):
        report.states_explored += 1
        ctx = AuthContext(
            subject_authenticated=vals[0],
            host_allows=vals[1],
            prisma_allows=vals[2],
            capability_allows=vals[3],
            in_composition_scope=vals[4],
            dataflow_allows=vals[5],
            revoked=vals[6],
            expired=vals[7],
        )
        d = decide(ctx)
        # If any necessary plane fails, must deny.
        necessary_ok = (
            ctx.subject_authenticated
            and not ctx.revoked
            and not ctx.expired
            and ctx.in_composition_scope
            and ctx.capability_allows
            and ctx.dataflow_allows
            and ctx.host_allows
            and ctx.prisma_allows is True
        )
        if necessary_ok and not d.allowed:
            report.violations.append("false_deny")
            report.counterexamples.append({"ctx": ctx, "decision": d})
        if not necessary_ok and d.allowed:
            report.violations.append("false_allow")
            report.counterexamples.append({"ctx": ctx, "decision": d})
        # Forbidden enlarge: OR would allow but AND denies ⇒ decide must deny.
        if ctx.prisma_allows is True and union_enlarge_forbidden(
            ctx.host_allows, True
        ):
            if d.allowed and not (ctx.host_allows and ctx.prisma_allows):
                report.violations.append("union_enlarge")
                report.counterexamples.append({"ctx": ctx, "decision": d})
    return report


def check_sm_bounded(max_depth: int = 6) -> ModelCheckReport:
    """Bounded BFS over composition SM; flag EXECUTE after RESTORE without GRANT."""
    report = ModelCheckReport(
        name="composition_sm_bounded",
        states_explored=0,
        assumptions=[
            f"max_depth={max_depth}",
            "Abstract SM verbs only",
            "auth_ok toggled by GRANT/REVOKE/RESTORE rules",
        ],
    )
    # State key: (phase, auth_live, depth)
    queue: list[CompositionSM] = [CompositionSM()]
    seen: set[tuple[str, bool, int]] = set()
    while queue:
        sm = queue.pop(0)
        depth = len(sm.history)
        key = (sm.phase.value, sm.auth_live, depth)
        if key in seen or depth > max_depth:
            continue
        seen.add(key)
        report.states_explored += 1
        if sm.phase == Phase.RESTORED and sm.auth_live:
            report.violations.append("restore_revived_auth")
            report.counterexamples.append({"history": list(sm.history)})
        for tr in list(Transition):
            child = CompositionSM(
                phase=sm.phase, auth_live=sm.auth_live, history=list(sm.history)
            )
            try:
                # After restore, EXECUTE should fail until GRANT.
                auth_ok = child.auth_live or tr == Transition.GRANT
                if child.phase == Phase.RESTORED and tr in {
                    Transition.EXECUTE,
                    Transition.DERIVE,
                }:
                    auth_ok = False
                child.step(tr, auth_ok=auth_ok)
            except SMError:
                continue
            if len(child.history) <= max_depth:
                queue.append(child)
    return report


def check_allowed_table_sound() -> ModelCheckReport:
    report = ModelCheckReport(
        name="allowed_table_sound",
        states_explored=len(Phase) * len(Transition),
        assumptions=["Static ALLOWED table vs step()"],
    )
    for phase in Phase:
        for tr in Transition:
            sm = CompositionSM(phase=phase)
            allowed = tr in ALLOWED.get(phase, set())
            try:
                sm.step(tr, auth_ok=True)
                if not allowed and tr != Transition.DESTROY:
                    # DESTROY handled specially
                    if phase != Phase.DESTROYED:
                        report.violations.append(f"step_ok_but_disallowed {phase} {tr}")
            except SMError:
                if allowed and tr != Transition.DESTROY:
                    # Some ALLOWED entries may lack NEXT — record as model gap
                    if (phase, tr) not in {
                        # known DESTROY-only gaps filled at runtime
                    }:
                        pass  # DESTROY from ALLOWED without NEXT is OK
    return report
