from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class IsolationError(Exception):
    pass


@dataclass
class CallContext:
    composition_id: str
    subject_id: str
    partition: str
    resource: str
    generation: int


@dataclass
class SharedModuleBroker:
    """Same module_id may serve many compositions — contexts never auto-merge."""

    module_id: str
    caches: dict[str, dict[str, Any]] = field(default_factory=dict)
    results: dict[str, list[Any]] = field(default_factory=dict)
    grants: dict[tuple[str, str, str], set[str]] = field(default_factory=dict)

    def grant(
        self,
        composition_id: str,
        subject_id: str,
        resource: str,
        kinds: set[str],
    ) -> None:
        self.grants[(composition_id, subject_id, resource)] = set(kinds)

    def invoke(self, ctx: CallContext, payload: Any) -> Any:
        kinds = self.grants.get((ctx.composition_id, ctx.subject_id, ctx.resource), set())
        if not ({"read", "execute"} & kinds):
            raise IsolationError(
                f"{ctx.subject_id} denied in {ctx.composition_id} on shared {self.module_id}"
            )
        bag = self.caches.setdefault(ctx.composition_id, {})
        ckey = f"{ctx.partition}:{ctx.resource}:{ctx.subject_id}"
        bag[ckey] = {
            "payload_digest": hash(str(payload)) % (10**9),
            "gen": ctx.generation,
        }
        out = {
            "module_id": self.module_id,
            "composition_id": ctx.composition_id,
            "subject_id": ctx.subject_id,
            "partition": ctx.partition,
            "echo": payload,
        }
        self.results.setdefault(ctx.composition_id, []).append(out)
        return out

    def cache_of(self, composition_id: str) -> dict[str, Any]:
        return dict(self.caches.get(composition_id, {}))

    def assert_no_bleed(self, comp_a: str, comp_b: str) -> None:
        ca, cb = self.caches.get(comp_a, {}), self.caches.get(comp_b, {})
        if ca is cb and ca is not None and comp_a != comp_b:
            # distinct composition ids must not share the same dict object
            if self.caches.get(comp_a) is self.caches.get(comp_b):
                raise IsolationError("shared cache object identity")
        for k in set(ca) & set(cb):
            if ca[k] is cb[k]:
                raise IsolationError(f"cache value identity bleed on {k}")
