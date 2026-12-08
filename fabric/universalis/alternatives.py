from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ArchScore:
    name: str
    safety: int
    dynamic_ext: int
    txn_correctness: int
    revoke_prop: int
    concurrency: int
    recovery: int
    native_port: int
    maintenance: int  # higher = easier maintenance


# Qualitative 1–5 research scores under comparable host-bridge conditions.
# No winner pre-declared; Native measurements BLOCKED.
ALTERNATIVES = [
    ArchScore("A_StaticBoundedDAG", 5, 2, 4, 4, 4, 3, 4, 5),
    ArchScore("B_VersionedCompositionGraph", 4, 5, 5, 4, 3, 4, 3, 3),
    ArchScore("C_EventDrivenTransactional", 4, 5, 5, 5, 3, 5, 2, 2),
]


def scorecard() -> list[dict]:
    return [a.__dict__ for a in ALTERNATIVES]
