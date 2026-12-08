from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Phase(str, Enum):
    VOID = "VOID"
    CREATED = "CREATED"
    ATTACHED = "ATTACHED"
    CONNECTED = "CONNECTED"
    GRANTED = "GRANTED"
    EXECUTING = "EXECUTING"
    DERIVED = "DERIVED"
    REVOKED = "REVOKED"
    DETACHED = "DETACHED"
    SAVED = "SAVED"
    RESTORED = "RESTORED"
    DESTROYED = "DESTROYED"


class Transition(str, Enum):
    CREATE = "CREATE"
    ATTACH = "ATTACH"
    CONNECT = "CONNECT"
    GRANT = "GRANT"
    EXECUTE = "EXECUTE"
    DERIVE = "DERIVE"
    REVOKE = "REVOKE"
    DETACH = "DETACH"
    SAVE = "SAVE"
    RESTORE = "RESTORE"
    DESTROY = "DESTROY"


class SMError(Exception):
    pass


# Allowed edges (bounded abstract model aligned with portable core verbs).
ALLOWED: dict[Phase, set[Transition]] = {
    Phase.VOID: {Transition.CREATE},
    Phase.CREATED: {Transition.ATTACH, Transition.DESTROY, Transition.SAVE},
    Phase.ATTACHED: {
        Transition.CONNECT,
        Transition.DETACH,
        Transition.DESTROY,
        Transition.SAVE,
        Transition.GRANT,
    },
    Phase.CONNECTED: {
        Transition.GRANT,
        Transition.EXECUTE,
        Transition.DETACH,
        Transition.SAVE,
        Transition.DESTROY,
        Transition.REVOKE,
    },
    Phase.GRANTED: {
        Transition.EXECUTE,
        Transition.DERIVE,
        Transition.REVOKE,
        Transition.SAVE,
        Transition.DETACH,
        Transition.DESTROY,
        Transition.CONNECT,
    },
    Phase.EXECUTING: {
        Transition.DERIVE,
        Transition.REVOKE,
        Transition.SAVE,
        Transition.DETACH,
        Transition.DESTROY,
        Transition.EXECUTE,
        Transition.GRANT,
    },
    Phase.DERIVED: {
        Transition.REVOKE,
        Transition.SAVE,
        Transition.EXECUTE,
        Transition.DETACH,
        Transition.DESTROY,
        Transition.GRANT,
    },
    Phase.REVOKED: {
        Transition.GRANT,  # re-authorize
        Transition.DETACH,
        Transition.SAVE,
        Transition.DESTROY,
        Transition.RESTORE,
    },
    Phase.DETACHED: {Transition.ATTACH, Transition.DESTROY, Transition.SAVE, Transition.RESTORE},
    Phase.SAVED: {Transition.RESTORE, Transition.DESTROY, Transition.ATTACH, Transition.GRANT},
    Phase.RESTORED: {
        Transition.GRANT,
        Transition.CONNECT,
        Transition.EXECUTE,
        Transition.REVOKE,
        Transition.SAVE,
        Transition.DESTROY,
        Transition.DETACH,
    },
    Phase.DESTROYED: set(),
}

NEXT: dict[tuple[Phase, Transition], Phase] = {
    (Phase.VOID, Transition.CREATE): Phase.CREATED,
    (Phase.CREATED, Transition.ATTACH): Phase.ATTACHED,
    (Phase.ATTACHED, Transition.CONNECT): Phase.CONNECTED,
    (Phase.ATTACHED, Transition.GRANT): Phase.GRANTED,
    (Phase.CONNECTED, Transition.GRANT): Phase.GRANTED,
    (Phase.GRANTED, Transition.EXECUTE): Phase.EXECUTING,
    (Phase.CONNECTED, Transition.EXECUTE): Phase.EXECUTING,
    (Phase.EXECUTING, Transition.DERIVE): Phase.DERIVED,
    (Phase.GRANTED, Transition.DERIVE): Phase.DERIVED,
    (Phase.DERIVED, Transition.REVOKE): Phase.REVOKED,
    (Phase.EXECUTING, Transition.REVOKE): Phase.REVOKED,
    (Phase.GRANTED, Transition.REVOKE): Phase.REVOKED,
    (Phase.CONNECTED, Transition.REVOKE): Phase.REVOKED,
    (Phase.REVOKED, Transition.GRANT): Phase.GRANTED,
    (Phase.ATTACHED, Transition.DETACH): Phase.DETACHED,
    (Phase.CONNECTED, Transition.DETACH): Phase.DETACHED,
    (Phase.GRANTED, Transition.DETACH): Phase.DETACHED,
    (Phase.EXECUTING, Transition.DETACH): Phase.DETACHED,
    (Phase.DERIVED, Transition.DETACH): Phase.DETACHED,
    (Phase.REVOKED, Transition.DETACH): Phase.DETACHED,
    (Phase.RESTORED, Transition.DETACH): Phase.DETACHED,
    (Phase.DETACHED, Transition.ATTACH): Phase.ATTACHED,
    (Phase.CREATED, Transition.SAVE): Phase.SAVED,
    (Phase.ATTACHED, Transition.SAVE): Phase.SAVED,
    (Phase.CONNECTED, Transition.SAVE): Phase.SAVED,
    (Phase.GRANTED, Transition.SAVE): Phase.SAVED,
    (Phase.EXECUTING, Transition.SAVE): Phase.SAVED,
    (Phase.DERIVED, Transition.SAVE): Phase.SAVED,
    (Phase.REVOKED, Transition.SAVE): Phase.SAVED,
    (Phase.DETACHED, Transition.SAVE): Phase.SAVED,
    (Phase.RESTORED, Transition.SAVE): Phase.SAVED,
    (Phase.SAVED, Transition.RESTORE): Phase.RESTORED,
    (Phase.REVOKED, Transition.RESTORE): Phase.RESTORED,
    (Phase.DETACHED, Transition.RESTORE): Phase.RESTORED,
    (Phase.RESTORED, Transition.GRANT): Phase.GRANTED,
    (Phase.RESTORED, Transition.CONNECT): Phase.CONNECTED,
    (Phase.RESTORED, Transition.EXECUTE): Phase.EXECUTING,
    (Phase.RESTORED, Transition.REVOKE): Phase.REVOKED,
    (Phase.SAVED, Transition.ATTACH): Phase.ATTACHED,
    (Phase.SAVED, Transition.GRANT): Phase.GRANTED,
    (Phase.DERIVED, Transition.EXECUTE): Phase.EXECUTING,
    (Phase.DERIVED, Transition.GRANT): Phase.GRANTED,
    (Phase.EXECUTING, Transition.EXECUTE): Phase.EXECUTING,
    (Phase.EXECUTING, Transition.GRANT): Phase.GRANTED,
    (Phase.GRANTED, Transition.CONNECT): Phase.CONNECTED,
    (Phase.GRANTED, Transition.GRANT): Phase.GRANTED,
}


@dataclass
class CompositionSM:
    phase: Phase = Phase.VOID
    auth_live: bool = False
    history: list[str] = field(default_factory=list)

    def step(self, tr: Transition, *, auth_ok: bool = True) -> Phase:
        if tr not in ALLOWED.get(self.phase, set()):
            raise SMError(f"illegal {tr} from {self.phase}")
        # Privilege-sensitive transitions require live auth.
        if tr in {
            Transition.EXECUTE,
            Transition.DERIVE,
            Transition.GRANT,
        } and not auth_ok:
            raise SMError(f"{tr} denied: auth_ok=false")
        if tr == Transition.REVOKE:
            self.auth_live = False
        if tr == Transition.GRANT and auth_ok:
            self.auth_live = True
        if tr == Transition.RESTORE:
            # Restore layout/state ≠ restore auth.
            self.auth_live = False
        key = (self.phase, tr)
        if key not in NEXT and tr == Transition.DESTROY:
            self.phase = Phase.DESTROYED
            self.history.append(f"{tr}->DESTROYED")
            return self.phase
        if key not in NEXT:
            # DESTROY from most phases
            if tr == Transition.DESTROY:
                self.phase = Phase.DESTROYED
                self.history.append(f"{tr}->DESTROYED")
                return self.phase
            raise SMError(f"no next for {key}")
        self.phase = NEXT[key]
        self.history.append(f"{tr}->{self.phase}")
        return self.phase


def restore_does_not_revive_auth(sm: CompositionSM) -> bool:
    """Invariant: after RESTORE, auth_live must be false until GRANT."""
    return not sm.auth_live
