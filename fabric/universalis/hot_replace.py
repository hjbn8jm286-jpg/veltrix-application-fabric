from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .contract import CapabilityContract
from .typesys import contracts_compatible
from .versioned_graph import VersionedComposition


class ReplacePhase(str, Enum):
    DRAIN = "drain"
    VALIDATE = "validate"
    REAUTH = "reauth"
    MIGRATE = "migrate"
    SWITCH = "switch"
    ROLLBACK = "rollback"
    DONE = "done"
    FAILED = "failed"


@dataclass
class HotReplacePlan:
    old_module: str
    new_module: str
    old_caps: list[CapabilityContract]
    new_caps: list[CapabilityContract]
    drained: bool = False
    state_saved: dict[str, Any] = field(default_factory=dict)
    reauthorized: bool = False
    phase: ReplacePhase = ReplacePhase.DRAIN
    log: list[str] = field(default_factory=list)


def hot_replace(
    graph: VersionedComposition,
    plan: HotReplacePlan,
    *,
    auth_generation: int,
    grant_new: bool,
    migrate_ok: bool,
) -> HotReplacePlan:
    """Hot replace without copying old module grants to new module."""
    cur = graph.versions[graph.current]
    if plan.old_module not in cur.members:
        plan.phase = ReplacePhase.FAILED
        plan.log.append("old_missing")
        return plan

    plan.phase = ReplacePhase.DRAIN
    plan.drained = True
    plan.log.append("drained")

    plan.phase = ReplacePhase.VALIDATE
    # Every old producer/consumer edge capability must have compatible new contract
    if not plan.new_caps:
        plan.phase = ReplacePhase.FAILED
        plan.log.append("no_new_caps")
        return plan
    for oc in plan.old_caps:
        if not any(contracts_compatible(oc, nc) or contracts_compatible(nc, oc) for nc in plan.new_caps):
            # require at least one new cap compatible as replacement producer
            if not any(contracts_compatible(nc, oc) for nc in plan.new_caps):
                plan.phase = ReplacePhase.ROLLBACK
                plan.log.append("incompatible_caps")
                return plan
    plan.log.append("validated")

    plan.phase = ReplacePhase.REAUTH
    if not grant_new:
        plan.phase = ReplacePhase.ROLLBACK
        plan.log.append("reauth_denied")
        return plan
    plan.reauthorized = True
    # Explicit: do NOT copy old grants — caller must grant fresh
    plan.log.append("reauth_fresh_only")

    plan.phase = ReplacePhase.MIGRATE
    if not migrate_ok:
        plan.phase = ReplacePhase.ROLLBACK
        plan.log.append("migrate_failed")
        return plan
    plan.log.append("migrated")

    plan.phase = ReplacePhase.SWITCH
    members = [plan.new_module if m == plan.old_module else m for m in cur.members]
    if plan.new_module not in members:
        members.append(plan.new_module)
    edges = []
    for e in cur.edges:
        ne = dict(e)
        if ne["from"] == plan.old_module:
            ne["from"] = plan.new_module
        if ne["to"] == plan.old_module:
            ne["to"] = plan.new_module
        edges.append(ne)
    graph.commit(members=members, edges=edges, auth_generation=auth_generation)
    plan.phase = ReplacePhase.DONE
    plan.log.append(f"switched_v{graph.current}")
    return plan
