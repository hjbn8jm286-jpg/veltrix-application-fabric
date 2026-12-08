from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class OpState(str, Enum):
    ACCEPTED = "accepted"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    DUPLICATE = "duplicate"


@dataclass
class OperationRecord:
    op_id: str
    state: OpState
    composition_id: str
    side_effects: list[str] = field(default_factory=list)


@dataclass
class RecoverableLog:
    """Durable op-id log — not cross-service global atomicity."""

    records: dict[str, OperationRecord] = field(default_factory=dict)

    def begin(self, op_id: str, composition_id: str) -> OperationRecord:
        if op_id in self.records:
            existing = self.records[op_id]
            if existing.state == OpState.DONE:
                existing.state = OpState.DUPLICATE
                return existing
            return existing
        rec = OperationRecord(op_id, OpState.ACCEPTED, composition_id)
        self.records[op_id] = rec
        return rec

    def complete(self, op_id: str, *, side_effects: list[str] | None = None) -> None:
        rec = self.records[op_id]
        if rec.state == OpState.DONE:
            rec.state = OpState.DUPLICATE
            return
        rec.state = OpState.DONE
        if side_effects:
            # External side effects may be irreversible — recorded honestly
            rec.side_effects.extend(side_effects)

    def recover(self, op_id: str) -> OperationRecord | None:
        return self.records.get(op_id)
