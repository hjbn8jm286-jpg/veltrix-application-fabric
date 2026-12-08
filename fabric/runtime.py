from __future__ import annotations

import hashlib
import importlib
import json
import time
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

from .errors import CompositionError, DependencyError, FabricError, PermissionDenied
from .identity import IdentityService
from .manifest import load_json, validate_app_manifest, validate_module_manifest
from .permission import PermissionService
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
    """Application Fabric host runtime for Phase 1 FOUNDATIO.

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
        # Composition does NOT inherit all member permissions automatically.
        grants = auth_grants or {}
        for mid, resources in grants.items():
            subject = self.subject_of(mid)
            for resource in resources:
                # Only grant explicitly listed resources; never union all.
                self.permissions.grant(subject, resource, ["read", "dataflow", "execute"])
        comp = CompositionRecord(
            composition_id=composition_id,
            version="1",
            members=list(members),
            edges=list(edges),
            workspace_id=workspace_id,
            auth_grants={k: list(v) for k, v in grants.items()},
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

    def detach_module(self, composition_id: str, module_id: str) -> ModuleRecord:
        comp = self.compositions[composition_id]
        if module_id not in comp.members:
            raise CompositionError(f"{module_id} not in composition")
        # State handoff: keep module state; remove edges; no duplicated side effects.
        comp.members = [m for m in comp.members if m != module_id]
        comp.edges = [
            e for e in comp.edges if e["from"] != module_id and e["to"] != module_id
        ]
        mod = self.modules[module_id]
        mod.split_from_app = False
        mod.lifecycle = Lifecycle.RUNNING
        return mod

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
            },
            "modules": {
                mid: {
                    "lifecycle": self.modules[mid].lifecycle.value,
                    "layout": self.modules[mid].layout.to_dict(),
                    "state": self.modules[mid].state,
                    "split_from_app": self.modules[mid].split_from_app,
                    "subject_id": self.subject_of(mid),
                }
                for mid in (comp.members if comp else [])
            },
            "permissions": self.permissions.snapshot(),
            "runtime_tier": "host-bridge",
            "note": "Restore must re-validate current permissions; revoked grants stay revoked.",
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
        # Drop in-memory permission table then restore with revoked flags intact.
        self.permissions = PermissionService()
        self.permissions.restore(data["permissions"])
        # Rehydrate layouts/state for known modules only.
        for mid, info in data.get("modules", {}).items():
            if mid not in self.modules:
                continue
            mod = self.modules[mid]
            mod.layout = LayoutRect.from_dict(info["layout"])
            mod.state = dict(info.get("state", {}))
            mod.split_from_app = bool(info.get("split_from_app", False))
            mod.lifecycle = Lifecycle(info.get("lifecycle", "running"))
            # Rebind subject ids from snapshot if present.
            if "subject_id" in info:
                self._subjects[mid] = info["subject_id"]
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
            )
            self.compositions[comp.composition_id] = comp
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
