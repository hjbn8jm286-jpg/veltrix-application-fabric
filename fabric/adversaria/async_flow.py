from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class AsyncResult:
    op_id: str
    composition_id: str
    subject_id: str
    resource: str
    payload: Any
    issued_generation: int


@dataclass
class AsyncMailbox:
    """Delayed results must be re-authorized at delivery time."""

    inbox: list[AsyncResult] = field(default_factory=list)

    def enqueue(self, result: AsyncResult) -> None:
        self.inbox.append(result)

    def deliver(
        self,
        *,
        check: Callable[[str, str, str], bool],
        current_generation: int,
        composition_alive: Callable[[str], bool],
    ) -> list[Any]:
        accepted: list[Any] = []
        remaining: list[AsyncResult] = []
        for item in self.inbox:
            if not composition_alive(item.composition_id):
                # Composition torn down — drop, do not accept
                continue
            if item.issued_generation != current_generation:
                # Stale auth epoch — reject permanent acceptance of old legality
                continue
            if not check(item.subject_id, item.resource, item.composition_id):
                continue
            accepted.append(item.payload)
        self.inbox = remaining
        return accepted
