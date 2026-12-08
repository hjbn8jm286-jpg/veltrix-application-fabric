from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class PendingTask:
    op_id: str
    module_id: str
    composition_version: int
    subject_id: str
    resource: str
    payload: Any
    auth_generation: int


@dataclass
class AsyncTaskMigrator:
    queue: list[PendingTask] = field(default_factory=list)
    late: list[PendingTask] = field(default_factory=list)

    def enqueue(self, task: PendingTask) -> None:
        self.queue.append(task)

    def on_module_replaced(self, old: str, new: str) -> None:
        kept: list[PendingTask] = []
        for t in self.queue:
            if t.module_id == old:
                # Cancel in-flight for old module — do not auto-retarget grants
                self.late.append(t)
            else:
                kept.append(t)
        self.queue = kept

    def accept_result(
        self,
        task: PendingTask,
        *,
        current_version: int,
        current_auth_generation: int,
        check: Callable[[str, str], bool],
        composition_alive: bool,
    ) -> bool:
        if not composition_alive:
            return False
        if task.composition_version != current_version:
            return False
        if task.auth_generation != current_auth_generation:
            return False
        if not check(task.subject_id, task.resource):
            return False
        return True
