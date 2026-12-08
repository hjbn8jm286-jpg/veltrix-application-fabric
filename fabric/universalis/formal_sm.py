from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class DynPhase(str, Enum):
    IDLE = "IDLE"
    CONNECTING = "CONNECTING"
    NEGOTIATING = "NEGOTIATING"
    READY = "READY"
    EXECUTING = "EXECUTING"
    RECONFIGURING = "RECONFIGURING"
    DRAINING = "DRAINING"
    REPLACING = "REPLACING"
    MIGRATING = "MIGRATING"
    RECOVERING = "RECOVERING"
    REVOKED = "REVOKED"
    DESTROYED = "DESTROYED"


class DynTransition(str, Enum):
    CONNECT = "CONNECT"
    NEGOTIATE = "NEGOTIATE"
    EXECUTE = "EXECUTE"
    RECONFIGURE = "RECONFIGURE"
    REVOKE = "REVOKE"
    DRAIN = "DRAIN"
    REPLACE = "REPLACE"
    MIGRATE = "MIGRATE"
    RECOVER = "RECOVER"
    DESTROY = "DESTROY"
    ACCEPT = "ACCEPT"  # negotiation success → READY


ALLOWED: dict[DynPhase, set[DynTransition]] = {
    DynPhase.IDLE: {DynTransition.CONNECT, DynTransition.DESTROY},
    DynPhase.CONNECTING: {DynTransition.NEGOTIATE, DynTransition.DESTROY, DynTransition.REVOKE},
    DynPhase.NEGOTIATING: {
        DynTransition.ACCEPT,
        DynTransition.RECONFIGURE,
        DynTransition.DESTROY,
        DynTransition.REVOKE,
    },
    DynPhase.READY: {
        DynTransition.EXECUTE,
        DynTransition.RECONFIGURE,
        DynTransition.DRAIN,
        DynTransition.REVOKE,
        DynTransition.DESTROY,
    },
    DynPhase.EXECUTING: {
        DynTransition.RECONFIGURE,
        DynTransition.DRAIN,
        DynTransition.REVOKE,
        DynTransition.DESTROY,
        DynTransition.EXECUTE,
    },
    DynPhase.RECONFIGURING: {
        DynTransition.NEGOTIATE,
        DynTransition.DRAIN,
        DynTransition.REVOKE,
        DynTransition.DESTROY,
        DynTransition.EXECUTE,
    },
    DynPhase.DRAINING: {
        DynTransition.REPLACE,
        DynTransition.MIGRATE,
        DynTransition.REVOKE,
        DynTransition.DESTROY,
    },
    DynPhase.REPLACING: {DynTransition.MIGRATE, DynTransition.RECOVER, DynTransition.DESTROY},
    DynPhase.MIGRATING: {DynTransition.RECOVER, DynTransition.EXECUTE, DynTransition.DESTROY},
    DynPhase.RECOVERING: {DynTransition.EXECUTE, DynTransition.DESTROY, DynTransition.REVOKE},
    DynPhase.REVOKED: {DynTransition.RECOVER, DynTransition.DESTROY, DynTransition.NEGOTIATE},
    DynPhase.DESTROYED: set(),
}

NEXT: dict[tuple[DynPhase, DynTransition], DynPhase] = {
    (DynPhase.IDLE, DynTransition.CONNECT): DynPhase.CONNECTING,
    (DynPhase.CONNECTING, DynTransition.NEGOTIATE): DynPhase.NEGOTIATING,
    (DynPhase.NEGOTIATING, DynTransition.ACCEPT): DynPhase.READY,
    (DynPhase.NEGOTIATING, DynTransition.RECONFIGURE): DynPhase.RECONFIGURING,
    (DynPhase.READY, DynTransition.EXECUTE): DynPhase.EXECUTING,
    (DynPhase.EXECUTING, DynTransition.EXECUTE): DynPhase.EXECUTING,
    (DynPhase.EXECUTING, DynTransition.RECONFIGURE): DynPhase.RECONFIGURING,
    (DynPhase.RECONFIGURING, DynTransition.NEGOTIATE): DynPhase.NEGOTIATING,
    (DynPhase.RECONFIGURING, DynTransition.EXECUTE): DynPhase.EXECUTING,
    (DynPhase.READY, DynTransition.DRAIN): DynPhase.DRAINING,
    (DynPhase.EXECUTING, DynTransition.DRAIN): DynPhase.DRAINING,
    (DynPhase.RECONFIGURING, DynTransition.DRAIN): DynPhase.DRAINING,
    (DynPhase.DRAINING, DynTransition.REPLACE): DynPhase.REPLACING,
    (DynPhase.DRAINING, DynTransition.MIGRATE): DynPhase.MIGRATING,
    (DynPhase.REPLACING, DynTransition.MIGRATE): DynPhase.MIGRATING,
    (DynPhase.MIGRATING, DynTransition.EXECUTE): DynPhase.EXECUTING,
    (DynPhase.MIGRATING, DynTransition.RECOVER): DynPhase.RECOVERING,
    (DynPhase.REPLACING, DynTransition.RECOVER): DynPhase.RECOVERING,
    (DynPhase.RECOVERING, DynTransition.EXECUTE): DynPhase.EXECUTING,
    (DynPhase.NEGOTIATING, DynTransition.REVOKE): DynPhase.REVOKED,
    (DynPhase.READY, DynTransition.REVOKE): DynPhase.REVOKED,
    (DynPhase.EXECUTING, DynTransition.REVOKE): DynPhase.REVOKED,
    (DynPhase.RECONFIGURING, DynTransition.REVOKE): DynPhase.REVOKED,
    (DynPhase.DRAINING, DynTransition.REVOKE): DynPhase.REVOKED,
    (DynPhase.CONNECTING, DynTransition.REVOKE): DynPhase.REVOKED,
    (DynPhase.REVOKED, DynTransition.NEGOTIATE): DynPhase.NEGOTIATING,
    (DynPhase.REVOKED, DynTransition.RECOVER): DynPhase.RECOVERING,
}


@dataclass
class DynamicCompositionSM:
    phase: DynPhase = DynPhase.IDLE
    history: list[str] = field(default_factory=list)

    def step(self, tr: DynTransition, *, auth_ok: bool = True) -> DynPhase:
        if tr not in ALLOWED.get(self.phase, set()):
            raise ValueError(f"illegal {tr} from {self.phase}")
        if tr in {
            DynTransition.EXECUTE,
            DynTransition.NEGOTIATE,
            DynTransition.REPLACE,
            DynTransition.ACCEPT,
        } and not auth_ok:
            raise ValueError(f"{tr} denied")
        if tr == DynTransition.DESTROY:
            self.phase = DynPhase.DESTROYED
            self.history.append("DESTROY")
            return self.phase
        key = (self.phase, tr)
        if key not in NEXT:
            raise ValueError(f"no next {key}")
        self.phase = NEXT[key]
        self.history.append(f"{tr}->{self.phase}")
        return self.phase
