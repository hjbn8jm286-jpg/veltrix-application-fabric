from __future__ import annotations

import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from concurrent.futures import as_completed
from dataclasses import dataclass, field
from typing import Any, Callable


class HarnessError(Exception):
    pass


@dataclass
class ConcurrentHarness:
    """Bounded concurrent test harness — never Barrier-mismatch hang.

    Historical defect retained as evidence: Barrier(8) with 9 participants
    aborted PROBATIO run (task 923609). This harness requires explicit n.
    """

    n_participants: int
    barrier_timeout_s: float = 5.0
    join_timeout_s: float = 30.0
    errors: list[str] = field(default_factory=list)
    alive: dict[str, bool] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.n_participants < 1:
            raise HarnessError("n_participants must be >= 1")
        self._barrier = threading.Barrier(
            self.n_participants, action=None, timeout=self.barrier_timeout_s
        )

    def sync(self, name: str = "anon") -> None:
        self.alive[name] = True
        try:
            self._barrier.wait(timeout=self.barrier_timeout_s)
        except threading.BrokenBarrierError as exc:
            raise HarnessError(f"barrier broken for {name}: {exc}") from exc
        except TimeoutError as exc:
            raise HarnessError(f"barrier timeout for {name}") from exc

    def run(
        self,
        workers: list[tuple[str, Callable[[], Any]]],
    ) -> list[Any]:
        if len(workers) != self.n_participants:
            raise HarnessError(
                f"worker count {len(workers)} != n_participants {self.n_participants} "
                f"(historical Barrier mismatch class of bug)"
            )
        results: list[Any] = []
        with ThreadPoolExecutor(max_workers=self.n_participants) as pool:
            futs = {
                pool.submit(self._wrap, name, fn): name for name, fn in workers
            }
            try:
                for fut in as_completed(futs, timeout=self.join_timeout_s):
                    name = futs[fut]
                    try:
                        results.append(fut.result(timeout=0))
                        self.alive[name] = False
                    except Exception as exc:  # noqa: BLE001
                        tb = traceback.format_exc()
                        self.errors.append(f"{name}: {exc}\n{tb}")
                        raise HarnessError(f"worker {name} failed: {exc}") from exc
            except FuturesTimeout as exc:
                hanging = [n for n, a in self.alive.items() if a]
                raise HarnessError(
                    f"join timeout; possibly alive={hanging}"
                ) from exc
        if self.errors:
            raise HarnessError("; ".join(self.errors))
        return results

    def _wrap(self, name: str, fn: Callable[[], Any]) -> Any:
        self.alive[name] = True
        try:
            return fn()
        finally:
            self.alive[name] = False
