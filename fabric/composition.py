from __future__ import annotations

import copy
import json
import time
from dataclasses import dataclass, field
from typing import Any

from .compat import version_in_range
from .errors import CompositionError, DependencyError, FabricError, PermissionDenied
from .types import CompositionRecord, Lifecycle, ModuleRecord, PermissionKind


@dataclass
class EdgeSpec:
    src: str
    dst: str
    capability: str
    input_type: str | None = None
    output_type: str | None = None
    mode: str = "serial"  # serial|parallel|conditional
    condition: str | None = None

    def as_dict(self) -> dict[str, Any]:
        d = {
            "from": self.src,
            "to": self.dst,
            "capability": self.capability,
            "mode": self.mode,
        }
        if self.input_type:
            d["input_type"] = self.input_type
        if self.output_type:
            d["output_type"] = self.output_type
        if self.condition:
            d["condition"] = self.condition
        return d


@dataclass
class DerivedArtifact:
    artifact_id: str
    source_resource: str
    producer: str
    digest: str | None
    authorized_readers: set[str] = field(default_factory=set)


class CompositionCoordinator:
    """Application Fabric COMPOSITIO coordinator (host-bridge).

    Owns dynamic graph mutation, typed edge matching, nested compositions,
    hop-by-hop authorization, atomic apply, and event subscription cleanup.
    Does not implement a second Agent runtime.
    """

    def __init__(self, runtime: Any) -> None:
        self.rt = runtime
        self.events: dict[str, list[str]] = {}  # topic -> module_ids
        self.derived: dict[str, DerivedArtifact] = {}
        self.side_effect_runs: set[str] = set()
        self.txn_log: list[dict[str, Any]] = []
        self.metrics: list[dict[str, Any]] = []

    def _now(self) -> float:
        return time.perf_counter()

    def _metric(self, name: str, started: float, **extra: Any) -> None:
        self.metrics.append(
            {"name": name, "ms": round((self._now() - started) * 1000, 3), **extra}
        )

    def mint_uec_subject(self, composition_id: str) -> str:
        ident = self.rt.identity.mint("composition", composition_id)
        return ident.subject_id

    def validate_edge_types(self, edge: EdgeSpec) -> None:
        src = self.rt.modules[edge.src]
        dst = self.rt.modules[edge.dst]
        src_caps = {c.name: c for c in src.capabilities}
        dst_caps = {c.name: c for c in dst.capabilities}
        if edge.capability not in dst_caps:
            raise CompositionError(
                f"undeclared destination capability {edge.capability} on {edge.dst}"
            )
        # Prefer emit/browse outputs when present for type continuity checks.
        out_type = edge.output_type
        if out_type is None:
            for candidate in ("emit", "browse", "verify", "ingest", "build"):
                if candidate in src_caps:
                    out_type = src_caps[candidate].output_type
                    break
        in_type = edge.input_type or dst_caps[edge.capability].input_type
        if out_type and in_type and out_type != in_type and in_type != "any" and out_type != "any":
            # Allow known pipeline aliases used by FOUNDATIO/COMPOSITIO demos.
            aliases = {
                ("TextDocument", "VerifyRequest"),
                ("TextDigest", "VerifyRequest"),
                ("VerifyResult", "ReportRequest"),
                ("TextDocument", "ReportRequest"),
            }
            if (out_type, in_type) not in aliases:
                raise CompositionError(
                    f"incompatible types {out_type} -> {in_type} on {edge.src}->{edge.dst}"
                )
        # Version gate on destination capability.
        dst_cap = dst_caps[edge.capability]
        if not version_in_range(dst_cap.interface_version, dst_cap.compatible_range):
            raise CompositionError(
                f"capability version {dst_cap.interface_version} outside {dst_cap.compatible_range}"
            )

    def ensure_compatible_module(
        self, module_id: str, *, required_range: str = ">=1.0,<2.0"
    ) -> None:
        mod: ModuleRecord = self.rt.modules[module_id]
        iface = mod.interface_version or "1.0"
        if not version_in_range(iface, required_range):
            raise CompositionError(
                f"module {module_id} interface {iface} incompatible with {required_range}"
            )

    def _snapshot_comp(self, composition_id: str) -> dict[str, Any]:
        comp: CompositionRecord = self.rt.compositions[composition_id]
        return {
            "members": list(comp.members),
            "edges": copy.deepcopy(comp.edges),
            "auth_grants": copy.deepcopy(comp.auth_grants),
            "config": copy.deepcopy(comp.config),
            "child_compositions": list(comp.child_compositions),
            "nested_of": comp.nested_of,
            "ephemeral": copy.deepcopy(comp.ephemeral),
        }

    def _restore_comp(self, composition_id: str, snap: dict[str, Any]) -> None:
        comp: CompositionRecord = self.rt.compositions[composition_id]
        comp.members = list(snap["members"])
        comp.edges = copy.deepcopy(snap["edges"])
        comp.auth_grants = copy.deepcopy(snap["auth_grants"])
        comp.config = copy.deepcopy(snap["config"])
        comp.child_compositions = list(snap["child_compositions"])
        comp.nested_of = snap["nested_of"]
        comp.ephemeral = copy.deepcopy(snap["ephemeral"])

    def apply_mutation(
        self,
        composition_id: str,
        *,
        add_members: list[str] | None = None,
        remove_members: list[str] | None = None,
        set_edges: list[dict[str, Any]] | None = None,
        add_edges: list[dict[str, Any]] | None = None,
        replace_module: tuple[str, str] | None = None,
    ) -> CompositionRecord:
        """Atomic composition mutation with rollback on failure."""
        t0 = self._now()
        if composition_id not in self.rt.compositions:
            raise CompositionError(f"unknown composition {composition_id}")
        before = self._snapshot_comp(composition_id)
        comp: CompositionRecord = self.rt.compositions[composition_id]
        try:
            members = list(comp.members)
            edges = copy.deepcopy(comp.edges)

            if replace_module:
                old, new = replace_module
                if old not in members:
                    raise CompositionError(f"replace source missing: {old}")
                if new not in self.rt.modules:
                    raise CompositionError(f"replace target missing: {new}")
                self.ensure_compatible_module(new)
                members = [new if m == old else m for m in members]
                for e in edges:
                    if e["from"] == old:
                        e["from"] = new
                    if e["to"] == old:
                        e["to"] = new

            for mid in add_members or []:
                if mid in members:
                    continue
                if mid not in self.rt.modules:
                    raise CompositionError(f"unknown member {mid}")
                if mid.startswith("comp."):
                    # nested composition reference handled separately
                    pass
                else:
                    if not self.rt.modules[mid].composable:
                        raise CompositionError(f"{mid} not composable")
                    self.ensure_compatible_module(mid)
                members.append(mid)

            for mid in remove_members or []:
                if mid not in members:
                    raise CompositionError(f"cannot remove missing member {mid}")
                members = [m for m in members if m != mid]
                edges = [e for e in edges if e["from"] != mid and e["to"] != mid]
                self.unsubscribe_all(mid)

            if add_edges:
                edges.extend(copy.deepcopy(add_edges))
            if set_edges is not None:
                edges = copy.deepcopy(set_edges)

            # Validate graph: membership → cycles → typed edges
            module_members = [m for m in members if m in self.rt.modules]
            nested_members = [m for m in members if m.startswith("comp.")]
            for e in edges:
                if e["from"] not in members or e["to"] not in members:
                    raise CompositionError(f"edge references non-member: {e}")
            self.rt._detect_cycle(
                module_members,
                [
                    e
                    for e in edges
                    if e["from"] in self.rt.modules and e["to"] in self.rt.modules
                ],
            )
            for e in edges:
                if e["from"] in self.rt.modules and e["to"] in self.rt.modules:
                    self.validate_edge_types(
                        EdgeSpec(
                            src=e["from"],
                            dst=e["to"],
                            capability=e.get("capability") or e.get("via") or "ingest",
                            input_type=e.get("input_type"),
                            output_type=e.get("output_type"),
                            mode=e.get("mode", "serial"),
                            condition=e.get("condition"),
                        )
                    )

            # Nested cycle check among compositions
            for nid in nested_members:
                self._assert_no_nested_cycle(composition_id, nid)

            comp.members = members
            comp.edges = edges
            # Mark dependents of removed/crashed modules.
            for mid in members:
                if mid in self.rt.modules and self.rt.modules[mid].lifecycle == Lifecycle.CRASHED:
                    self._mark_dependents_waiting(comp, mid)
            self.txn_log.append(
                {
                    "event": "apply_ok",
                    "composition_id": composition_id,
                    "before": before,
                    "after": self._snapshot_comp(composition_id),
                }
            )
            self._metric("compose_mutate", t0, composition_id=composition_id)
            return comp
        except Exception as exc:
            self._restore_comp(composition_id, before)
            self.txn_log.append(
                {
                    "event": "apply_rollback",
                    "composition_id": composition_id,
                    "error": str(exc),
                    "restored": before,
                }
            )
            self._metric("compose_mutate_fail", t0, composition_id=composition_id)
            raise

    def _assert_no_nested_cycle(self, parent_id: str, child_id: str, seen: set[str] | None = None) -> None:
        seen = seen or set()
        if child_id == parent_id or child_id in seen:
            raise DependencyError(f"cyclic nested composition {parent_id}<->{child_id}")
        seen.add(child_id)
        child = self.rt.compositions.get(child_id)
        if not child:
            return
        if child.nested_of == parent_id and parent_id in child.members:
            raise DependencyError("direct mutual nesting forbidden")
        for grand in child.child_compositions:
            self._assert_no_nested_cycle(parent_id, grand, seen)

    def nest(self, parent_id: str, child_id: str) -> CompositionRecord:
        if parent_id not in self.rt.compositions or child_id not in self.rt.compositions:
            raise CompositionError("parent/child composition missing")
        if parent_id == child_id:
            raise DependencyError("cannot nest composition in itself")
        self._assert_no_nested_cycle(parent_id, child_id)
        parent = self.rt.compositions[parent_id]
        child = self.rt.compositions[child_id]
        # Nesting must not enlarge permissions: no grant copy.
        if child_id not in parent.members:
            parent.members.append(child_id)
        if child_id not in parent.child_compositions:
            parent.child_compositions.append(child_id)
        child.nested_of = parent_id
        return parent

    def subscribe(self, module_id: str, topic: str) -> None:
        self.events.setdefault(topic, [])
        if module_id not in self.events[topic]:
            self.events[topic].append(module_id)
        mod = self.rt.modules[module_id]
        if topic not in mod.event_subscriptions:
            mod.event_subscriptions.append(topic)

    def unsubscribe_all(self, module_id: str) -> None:
        for topic, subs in list(self.events.items()):
            self.events[topic] = [m for m in subs if m != module_id]
        if module_id in self.rt.modules:
            self.rt.modules[module_id].event_subscriptions.clear()

    def publish(self, topic: str, payload: Any, *, resource: str) -> list[str]:
        delivered = []
        for mid in list(self.events.get(topic, [])):
            mod = self.rt.modules.get(mid)
            if not mod or mod.lifecycle in {Lifecycle.CRASHED, Lifecycle.STOPPED, Lifecycle.UNINSTALLED}:
                continue
            try:
                self.rt.permissions.check(
                    self.rt.subject_of(mid), resource, PermissionKind.EVENT
                )
            except PermissionDenied:
                continue
            delivered.append(mid)
        return delivered

    def register_derived(
        self,
        artifact_id: str,
        *,
        source_resource: str,
        producer: str,
        digest: str | None,
        readers: list[str],
    ) -> DerivedArtifact:
        art = DerivedArtifact(
            artifact_id=artifact_id,
            source_resource=source_resource,
            producer=producer,
            digest=digest,
            authorized_readers=set(readers),
        )
        self.derived[artifact_id] = art
        return art

    def check_derived_access(self, module_id: str, artifact_id: str) -> None:
        art = self.derived.get(artifact_id)
        if art is None:
            raise PermissionDenied(f"unknown derived artifact {artifact_id}")
        subject = self.rt.subject_of(module_id)
        # Must have explicit reader membership.
        if subject not in art.authorized_readers and module_id not in art.authorized_readers:
            raise PermissionDenied(f"{module_id} not authorized for derived {artifact_id}")
        # Scheme C join (half): live source grant is mandatory.
        # derived:* alone must NOT authorize after source revoke (info-flow).
        ok_source = self.rt.permissions.check(
            subject, art.source_resource, PermissionKind.READ, raise_on_deny=False
        )
        if not ok_source:
            raise PermissionDenied(
                f"derived access denied after source revoke for {module_id}/{artifact_id}"
            )
        # Optional plane: artifact grant when present strengthens, but source is required.
        _ = self.rt.permissions.check(
            subject, f"derived:{artifact_id}", PermissionKind.READ, raise_on_deny=False
        )

    def revoke_invalidates_edges(self, composition_id: str, module_id: str, resource: str) -> None:
        comp = self.rt.compositions[composition_id]
        # Drop edges that would transfer the revoked resource through this module.
        kept = []
        for e in comp.edges:
            if e.get("resource", resource) == resource and (
                e["from"] == module_id or e["to"] == module_id
            ):
                comp.ephemeral.setdefault("revoked_edges", []).append(e)
                continue
            kept.append(e)
        comp.edges = kept

    def _mark_dependents_waiting(self, comp: CompositionRecord, crashed: str) -> None:
        for e in comp.edges:
            if e["from"] == crashed and e["to"] in self.rt.modules:
                dep = self.rt.modules[e["to"]]
                if dep.lifecycle == Lifecycle.RUNNING:
                    dep.lifecycle = Lifecycle.WAITING
                    dep.state["wait_reason"] = f"upstream_crashed:{crashed}"

    def on_module_crash(self, composition_id: str, module_id: str) -> None:
        if composition_id not in self.rt.compositions:
            return
        comp = self.rt.compositions[composition_id]
        self._mark_dependents_waiting(comp, module_id)
        self.unsubscribe_all(module_id)

    def release_module_resources(self, module_id: str) -> dict[str, Any]:
        self.unsubscribe_all(module_id)
        mod = self.rt.modules[module_id]
        released = {
            "module_id": module_id,
            "subscriptions_cleared": True,
            "previous_lifecycle": mod.lifecycle.value,
        }
        mod.lifecycle = Lifecycle.STOPPED
        mod.event_subscriptions.clear()
        # Keep durable state; clear ephemeral runtime keys.
        for key in list(mod.state.keys()):
            if key.startswith("tmp_") or key.startswith("ephemeral_"):
                mod.state.pop(key, None)
        return released

    def run_pipeline(
        self,
        composition_id: str,
        *,
        start_payload: dict[str, Any],
        resource: str,
    ) -> dict[str, Any]:
        """Execute serial edges in topological order with hop-by-hop checks."""
        comp = self.rt.compositions[composition_id]
        # Build adjacency for module members only.
        members = [m for m in comp.members if m in self.rt.modules]
        indeg = {m: 0 for m in members}
        outs: dict[str, list[dict[str, Any]]] = {m: [] for m in members}
        for e in comp.edges:
            if e["from"] in indeg and e["to"] in indeg:
                outs[e["from"]].append(e)
                indeg[e["to"]] += 1
        queue = [m for m, d in indeg.items() if d == 0]
        order = []
        while queue:
            n = queue.pop(0)
            order.append(n)
            for e in outs[n]:
                indeg[e["to"]] -= 1
                if indeg[e["to"]] == 0:
                    queue.append(e["to"])
        if len(order) != len(members):
            raise DependencyError("pipeline blocked by cycle or disconnected deps")

        # A new pipeline execution is a new logical run (not a nested duplicate).
        run_token = f"run-{time.time_ns()}"
        results: dict[str, Any] = {}
        # Seed: invoke first module browse/build entry if present.
        first = order[0]
        first_caps = {c.name for c in self.rt.modules[first].capabilities}
        if "browse" in first_caps:
            results[first] = self.rt.invoke(
                first, "browse", start_payload, resource=resource
            )
        elif "build" in first_caps:
            results[first] = self.rt.invoke(
                first, "build", start_payload, resource=resource
            )
        else:
            raise FabricError(f"no entry capability on {first}")

        # Fire edges in topological destination order.
        pending = [e for e in comp.edges if e["from"] in members and e["to"] in members]
        for dst in order[1:]:
            incoming = [e for e in pending if e["to"] == dst]
            if not incoming:
                continue
            e = incoming[0]
            src = e["from"]
            if src not in results:
                continue
            if self.rt.modules[src].lifecycle == Lifecycle.CRASHED:
                self._mark_dependents_waiting(comp, src)
                results[dst] = {
                    "ok": False,
                    "status": "waiting",
                    "reason": f"upstream_crashed:{src}",
                    "simulated": False,
                }
                continue
            if self.rt.modules[dst].lifecycle == Lifecycle.WAITING:
                results[dst] = {
                    "ok": False,
                    "status": "waiting",
                    "reason": self.rt.modules[dst].state.get("wait_reason"),
                    "simulated": False,
                }
                continue
            cap = e.get("capability") or "ingest"
            payload = self._adapt_payload(src, dst, cap, results[src], resource)
            # Hop-by-hop
            self.rt.permissions.check(
                self.rt.subject_of(src), resource, PermissionKind.DATAFLOW
            )
            self.rt.permissions.check(
                self.rt.subject_of(dst), resource, PermissionKind.READ
            )
            side_key = (
                f"{composition_id}:{run_token}:{dst}:{cap}:"
                f"{json.dumps(payload, sort_keys=True, default=str)[:80]}"
            )
            dst_cap = {c.name: c for c in self.rt.modules[dst].capabilities}.get(cap)
            if dst_cap and dst_cap.side_effects and side_key in self.side_effect_runs:
                raise FabricError("refusing duplicate side-effectful invocation")
            results[dst] = self.rt.invoke(
                dst, cap, payload, resource=resource, require=PermissionKind.EXECUTE
            )
            if dst_cap and dst_cap.side_effects:
                self.side_effect_runs.add(side_key)
        return {"order": order, "results": results}

    def _adapt_payload(
        self, src: str, dst: str, cap: str, upstream: Any, resource: str
    ) -> dict[str, Any]:
        if not isinstance(upstream, dict):
            return {"resource": resource, "upstream": upstream}
        if cap == "ingest":
            return {
                "resource": resource,
                "text": upstream.get("text"),
                "digest": upstream.get("digest") or upstream.get("actual_digest"),
            }
        if cap == "build":
            return {
                "resource": resource,
                "name": upstream.get("name"),
                "text": upstream.get("text"),
                "digest": upstream.get("actual_digest") or upstream.get("digest"),
                "ok": upstream.get("ok"),
                "analysis_score": upstream.get("analysis_score"),
                "verify_result": upstream,
            }
        return {"resource": resource, **upstream}
