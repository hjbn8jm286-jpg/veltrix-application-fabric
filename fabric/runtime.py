from __future__ import annotations

import hashlib
import importlib
import json
import time
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

from .composition import CompositionCoordinator
from .errors import CompositionError, DependencyError, FabricError, PermissionDenied
from .identity import IdentityService
from .manifest import load_json, validate_app_manifest, validate_module_manifest
from .permission import PermissionService, mac_with_secret, verify_with_secret
from .state import PrismaLikeStore
from .types import (
    CompositionRecord,
    LayoutRect,
    Lifecycle,
    ModuleRecord,
    PermissionKind,
    WorkspaceRecord,
)


Handler = Callable[["FabricRuntime", ModuleRecord, Any], Any]


class FabricRuntime:
    """Application Fabric host runtime (FOUNDATIO + COMPOSITIO).

    Isolation is enforced by permission generations + per-module state bags.
    This is not VOS Capability EL0; native integration remains BLOCKED.
    """

    def __init__(self, root: Path, *, identity_secret: bytes | None = None) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.identity = IdentityService(identity_secret)
        self.permissions = PermissionService()
        self.store = PrismaLikeStore(self.root / "prisma")
        self.apps: dict[str, Any] = {}
        self.modules: dict[str, ModuleRecord] = {}
        self.handlers: dict[str, Handler] = {}
        self.compositions: dict[str, CompositionRecord] = {}
        self.workspaces: dict[str, WorkspaceRecord] = {}
        self.metrics: list[dict[str, Any]] = []
        self.faults: list[dict[str, Any]] = []
        self._subjects: dict[str, str] = {}
        self.coordinator = CompositionCoordinator(self)
        self.resource_leases: dict[str, int] = {}

    def _now(self) -> float:
        return time.perf_counter()

    def _metric(self, name: str, ms: float, **extra: Any) -> None:
        self.metrics.append({"name": name, "ms": round(ms * 1000, 3), **extra})

    def register_handler(self, module_id: str, capability: str, handler: Handler) -> None:
        self.handlers[f"{module_id}::{capability}"] = handler

    def install_app_manifest(self, path: Path) -> Any:
        data = load_json(path)
        app = validate_app_manifest(data)
        self.apps[app.app_id] = app
        return app

    def install_module_manifest(self, path: Path, *, verify_sig: bool = True) -> ModuleRecord:
        t0 = self._now()
        data = load_json(path)
        mod = validate_module_manifest(data, self.identity, verify_sig=verify_sig)
        # Reject undeclared privilege escalation attempts in resource_limits.
        if mod.resource_limits.get("request_root") is True:
            raise FabricError("malicious Manifest: request_root rejected")
        subject = self.identity.mint("module", mod.module_id)
        if not self.identity.verify(subject):
            raise FabricError("identity mint failed verification")
        self._subjects[mod.module_id] = subject.subject_id
        mod.lifecycle = Lifecycle.INSTALLED
        self.modules[mod.module_id] = mod
        self._metric("module_install", self._now() - t0, module_id=mod.module_id)
        return mod

    def subject_of(self, module_id: str) -> str:
        if module_id not in self._subjects:
            raise FabricError(f"unknown module subject: {module_id}")
        return self._subjects[module_id]

    def start_module(self, module_id: str) -> ModuleRecord:
        mod = self.modules[module_id]
        for dep in mod.dependencies:
            if dep not in self.modules:
                raise DependencyError(f"missing dependency {dep} for {module_id}")
            if self.modules[dep].lifecycle not in {
                Lifecycle.RUNNING,
                Lifecycle.LOADED,
                Lifecycle.PAUSED,
                Lifecycle.INSTALLED,
            }:
                raise DependencyError(f"dependency {dep} not available")
        mod.lifecycle = Lifecycle.RUNNING
        return mod

    def pause_module(self, module_id: str) -> ModuleRecord:
        mod = self.modules[module_id]
        mod.lifecycle = Lifecycle.PAUSED
        return mod

    def split_module(self, module_id: str) -> ModuleRecord:
        mod = self.modules[module_id]
        app = self.apps.get(mod.app_id)
        if app and not app.decomposable:
            raise CompositionError(f"app {mod.app_id} is not decomposable")
        if not mod.composable:
            raise CompositionError(f"module {module_id} not composable")
        mod.split_from_app = True
        mod.lifecycle = Lifecycle.RUNNING
        return mod

    def set_layout(self, module_id: str, rect: LayoutRect) -> ModuleRecord:
        mod = self.modules[module_id]
        if mod.lifecycle == Lifecycle.CRASHED:
            raise CompositionError("cannot layout crashed module")
        # Layout must not mutate functional state.
        before = json.dumps(mod.state, sort_keys=True)
        mod.layout = rect
        after = json.dumps(mod.state, sort_keys=True)
        if before != after:
            raise FabricError("layout mutated module state")
        self._metric("layout_update", 0.0, module_id=module_id)
        return mod

    def _detect_cycle(self, members: list[str], edges: list[dict[str, str]]) -> None:
        graph: dict[str, list[str]] = {m: [] for m in members}
        for e in edges:
            src, dst = e["from"], e["to"]
            if src not in graph or dst not in graph:
                raise CompositionError(f"edge references non-member: {e}")
            graph[src].append(dst)
        visiting: set[str] = set()
        visited: set[str] = set()

        def dfs(n: str) -> None:
            if n in visiting:
                raise DependencyError(f"cyclic composition involving {n}")
            if n in visited:
                return
            visiting.add(n)
            for nxt in graph[n]:
                dfs(nxt)
            visiting.remove(n)
            visited.add(n)

        for m in members:
            dfs(m)

    def compose(
        self,
        composition_id: str,
        members: list[str],
        edges: list[dict[str, str]],
        workspace_id: str,
        *,
        auth_grants: dict[str, list[str]] | None = None,
    ) -> CompositionRecord:
        t0 = self._now()
        for mid in members:
            if mid not in self.modules:
                raise CompositionError(f"unknown member {mid}")
            if not self.modules[mid].composable:
                raise CompositionError(f"{mid} not composable")
            if not self.modules[mid].split_from_app and self.modules[mid].lifecycle != Lifecycle.RUNNING:
                # Allow already running traditional modules; require split for fabric use.
                pass
        self._detect_cycle(members, edges)
        for e in edges:
            if e["from"] in self.modules and e["to"] in self.modules:
                from .composition import EdgeSpec

                self.coordinator.validate_edge_types(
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
        # Composition does NOT inherit all member permissions automatically.
        grants = auth_grants or {}
        for mid, resources in grants.items():
            subject = self.subject_of(mid)
            for resource in resources:
                # Only grant explicitly listed resources; never union all.
                self.permissions.grant(subject, resource, ["read", "dataflow", "execute"])
        uec = self.coordinator.mint_uec_subject(composition_id)
        comp = CompositionRecord(
            composition_id=composition_id,
            version="1",
            members=list(members),
            edges=list(edges),
            workspace_id=workspace_id,
            auth_grants={k: list(v) for k, v in grants.items()},
            uec_subject_id=uec,
        )
        self.compositions[composition_id] = comp
        ws = self.workspaces.get(workspace_id) or WorkspaceRecord(
            workspace_id=workspace_id,
            name=workspace_id,
            composition_id=composition_id,
            layouts={},
        )
        ws.composition_id = composition_id
        for mid in members:
            if mid in self.modules:
                ws.layouts[mid] = self.modules[mid].layout
        self.workspaces[workspace_id] = ws
        self._metric("compose", self._now() - t0, composition_id=composition_id)
        return comp

    def invoke(
        self,
        module_id: str,
        capability: str,
        payload: Any,
        *,
        resource: str,
        require: PermissionKind | str = PermissionKind.EXECUTE,
    ) -> Any:
        mod = self.modules[module_id]
        if mod.lifecycle == Lifecycle.PAUSED:
            raise FabricError(f"paused module {module_id} cannot run")
        if mod.lifecycle == Lifecycle.CRASHED:
            raise FabricError(f"crashed module {module_id} cannot run")
        if mod.lifecycle != Lifecycle.RUNNING:
            raise FabricError(f"module {module_id} not running")
        subject = self.subject_of(module_id)
        self.permissions.check(subject, resource, require)
        key = f"{module_id}::{capability}"
        if key not in self.handlers:
            raise FabricError(f"no handler for {key}")
        # Type check against declared capability.
        declared = {c.name: c for c in mod.capabilities}
        if capability not in declared:
            raise FabricError(f"undeclared capability {capability}")
        t0 = self._now()
        try:
            result = self.handlers[key](self, mod, payload)
        except PermissionDenied:
            raise
        except Exception as exc:  # noqa: BLE001
            mod.lifecycle = Lifecycle.CRASHED
            self.faults.append(
                {
                    "module_id": module_id,
                    "capability": capability,
                    "error": str(exc),
                    "trace": traceback.format_exc(limit=5),
                }
            )
            for cid in list(self.compositions):
                self.coordinator.on_module_crash(cid, module_id)
            raise
        self._metric(
            "invoke",
            self._now() - t0,
            module_id=module_id,
            capability=capability,
        )
        return result

    def transfer(
        self,
        composition_id: str,
        edge: dict[str, str],
        payload: Any,
        *,
        resource: str,
    ) -> Any:
        """Real dataflow along a composition edge with permission checks."""
        comp = self.compositions[composition_id]
        if edge not in comp.edges and edge not in [
            {"from": e["from"], "to": e["to"], "capability": e.get("capability", "")}
            for e in comp.edges
        ]:
            # Allow matching by from/to/capability.
            matched = None
            for e in comp.edges:
                if e["from"] == edge["from"] and e["to"] == edge["to"]:
                    matched = e
                    break
            if matched is None:
                raise CompositionError("edge not in composition")
            edge = matched
        src = edge["from"]
        dst = edge["to"]
        cap = edge.get("capability") or edge.get("via") or "ingest"
        # Source must be allowed to emit; destination must be allowed to read resource.
        self.permissions.check(self.subject_of(src), resource, PermissionKind.DATAFLOW)
        self.permissions.check(self.subject_of(dst), resource, PermissionKind.READ)
        return self.invoke(dst, cap, payload, resource=resource, require=PermissionKind.EXECUTE)

    def revoke_module_resource(self, module_id: str, resource: str) -> None:
        self.permissions.revoke(self.subject_of(module_id), resource)
        for cid, comp in self.compositions.items():
            if module_id in comp.members:
                self.coordinator.revoke_invalidates_edges(cid, module_id, resource)

    def detach_module(self, composition_id: str, module_id: str) -> ModuleRecord:
        self.coordinator.apply_mutation(composition_id, remove_members=[module_id])
        mod = self.modules[module_id]
        mod.split_from_app = False
        if mod.lifecycle not in {Lifecycle.CRASHED, Lifecycle.STOPPED}:
            mod.lifecycle = Lifecycle.RUNNING
        self.coordinator.unsubscribe_all(module_id)
        return mod

    def add_module(self, composition_id: str, module_id: str) -> CompositionRecord:
        t0 = self._now()
        out = self.coordinator.apply_mutation(composition_id, add_members=[module_id])
        self._metric("module_add", self._now() - t0, module_id=module_id)
        return out

    def reconnect(
        self, composition_id: str, edges: list[dict[str, Any]]
    ) -> CompositionRecord:
        return self.coordinator.apply_mutation(composition_id, set_edges=edges)

    def replace_module(
        self, composition_id: str, old_module_id: str, new_module_id: str
    ) -> CompositionRecord:
        return self.coordinator.apply_mutation(
            composition_id, replace_module=(old_module_id, new_module_id)
        )

    def save_workspace(self, workspace_id: str) -> Path:
        ws = self.workspaces[workspace_id]
        comp = None
        if ws.composition_id:
            comp = self.compositions[ws.composition_id]
        payload = {
            "schema": "Workspace.prisma.v1",
            "workspace_id": ws.workspace_id,
            "name": ws.name,
            "composition_id": ws.composition_id,
            "layouts": {k: v.to_dict() for k, v in ws.layouts.items()},
            "composition": None
            if comp is None
            else {
                "composition_id": comp.composition_id,
                "version": comp.version,
                "members": comp.members,
                "edges": comp.edges,
                "auth_grants": comp.auth_grants,
                "config": comp.config,
                "nested_of": comp.nested_of,
                "child_compositions": comp.child_compositions,
                "uec_subject_id": comp.uec_subject_id,
                "ephemeral": {
                    k: v
                    for k, v in comp.ephemeral.items()
                    if k != "secrets"
                },
            },
            "modules": {
                mid: {
                    "lifecycle": self.modules[mid].lifecycle.value,
                    "layout": self.modules[mid].layout.to_dict(),
                    "state": self.modules[mid].state,
                    "split_from_app": self.modules[mid].split_from_app,
                    "subject_id": self.subject_of(mid),
                    "event_subscriptions": list(
                        self.modules[mid].event_subscriptions
                    ),
                    "interface_version": self.modules[mid].interface_version,
                }
                for mid in (comp.members if comp else [])
                if mid in self.modules
            },
            "derived": {
                k: {
                    "artifact_id": v.artifact_id,
                    "source_resource": v.source_resource,
                    "producer": v.producer,
                    "digest": v.digest,
                    "authorized_readers": sorted(v.authorized_readers),
                }
                for k, v in self.coordinator.derived.items()
            },
            "permissions": self.permissions.snapshot(
                mac_fn=mac_with_secret(self.identity.permission_mac_key())
            ),
            "runtime_tier": "host-bridge",
            "fabric_phase": "COMPOSITIO",
            "note": (
                "Restore verifies permission MAC; tombstones block resurrection; "
                "subject ids reminted — snapshot subject_id is not authoritative."
            ),
        }
        path = self.store.save(f"Workspace-{workspace_id}", payload)
        # Also persist composition object candidate.
        if comp is not None:
            self.store.save(
                f"Composition-{comp.composition_id}",
                {
                    "schema": "Composition.prisma.v1",
                    "composition": payload["composition"],
                    "permissions_generation": self.permissions.generation,
                },
            )
        for mid in payload["modules"]:
            self.store.save(
                f"ModuleState-{mid}",
                {
                    "schema": "ModuleState.prisma.v1",
                    "module_id": mid,
                    "state": self.modules[mid].state,
                    "subject_id": self.subject_of(mid),
                },
            )
        return path

    def cold_restore(self, workspace_id: str) -> WorkspaceRecord:
        """Simulate cold restart: clear memory, reload prisma objects, re-check grants."""
        data = self.store.load(f"Workspace-{workspace_id}")
        # Drop in-memory permission table then restore with MAC + tombstone rules.
        self.permissions = PermissionService()
        self.permissions.restore(
            data["permissions"],
            verify_fn=verify_with_secret(self.identity.permission_mac_key()),
            require_mac=True,
        )
        # Rehydrate layouts/state for known modules only.
        for mid, info in data.get("modules", {}).items():
            if mid not in self.modules:
                continue
            mod = self.modules[mid]
            mod.layout = LayoutRect.from_dict(info["layout"])
            mod.state = dict(info.get("state", {}))
            mod.split_from_app = bool(info.get("split_from_app", False))
            mod.lifecycle = Lifecycle(info.get("lifecycle", "running"))
            mod.event_subscriptions = list(info.get("event_subscriptions", []))
            if "interface_version" in info:
                mod.interface_version = str(info["interface_version"])
            # Remint subject — do not trust snapshot subject_id (spoof defense).
            minted = self.identity.mint("module", mid)
            if not self.identity.verify(minted):
                raise FabricError(f"identity remint failed for {mid}")
            snap_sid = info.get("subject_id")
            if snap_sid and snap_sid != minted.subject_id:
                raise FabricError(
                    f"subject spoof rejected for {mid}: snapshot≠remint"
                )
            self._subjects[mid] = minted.subject_id
            for topic in mod.event_subscriptions:
                self.coordinator.subscribe(mid, topic)
        comp_data = data.get("composition")
        if comp_data:
            comp = CompositionRecord(
                composition_id=comp_data["composition_id"],
                version=str(comp_data.get("version", "1")),
                members=list(comp_data.get("members", [])),
                edges=list(comp_data.get("edges", [])),
                workspace_id=workspace_id,
                auth_grants=dict(comp_data.get("auth_grants", {})),
                config=dict(comp_data.get("config", {})),
                nested_of=comp_data.get("nested_of"),
                child_compositions=list(comp_data.get("child_compositions", [])),
                uec_subject_id=comp_data.get("uec_subject_id"),
                ephemeral=dict(comp_data.get("ephemeral", {})),
            )
            self.compositions[comp.composition_id] = comp
        for art_id, info in data.get("derived", {}).items():
            self.coordinator.register_derived(
                art_id,
                source_resource=info["source_resource"],
                producer=info["producer"],
                digest=info.get("digest"),
                readers=list(info.get("authorized_readers", [])),
            )
        ws = WorkspaceRecord(
            workspace_id=workspace_id,
            name=data.get("name", workspace_id),
            composition_id=data.get("composition_id"),
            layouts={
                k: LayoutRect.from_dict(v) for k, v in data.get("layouts", {}).items()
            },
            saved_at="restored",
        )
        self.workspaces[workspace_id] = ws
        return ws

    def traditional_window(self, app_id: str) -> dict[str, Any]:
        app = self.apps[app_id]
        return {
            "app_id": app.app_id,
            "mode": "traditional_window",
            "supported": app.traditional_window_ok,
            "note": "Non-decomposable apps keep normal window mode.",
        }


def content_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
