from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Lifecycle(str, Enum):
    INSTALLED = "installed"
    DISCOVERED = "discovered"
    LOADED = "loaded"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    UNINSTALLED = "uninstalled"
    CRASHED = "crashed"
    WAITING = "waiting"
    DEGRADED = "degraded"


class PermissionKind(str, Enum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    NETWORK = "network"
    DEVICE = "device"
    FILE = "file"
    EVENT = "event"
    DATAFLOW = "dataflow"
    RESOURCE = "resource"


@dataclass(frozen=True)
class CapabilitySpec:
    name: str
    input_type: str
    output_type: str
    permissions: tuple[str, ...] = ()
    timeout_ms: int = 5000
    side_effects: tuple[str, ...] = ()
    capability_id: str = ""
    interface_version: str = "1.0"
    resource_limits: tuple[tuple[str, Any], ...] = ()
    error_states: tuple[str, ...] = ("timeout", "denied", "crash", "incompatible")
    compatible_range: str = ">=1.0,<2.0"

    def resolved_id(self) -> str:
        return self.capability_id or self.name


@dataclass
class LayoutRect:
    x: float = 0.0
    y: float = 0.0
    w: float = 320.0
    h: float = 240.0

    def to_dict(self) -> dict[str, float]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LayoutRect":
        return cls(
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            w=float(data.get("w", 320.0)),
            h=float(data.get("h", 240.0)),
        )


@dataclass
class ModuleRecord:
    module_id: str
    app_id: str
    version: str
    developer: str
    signature: str
    capabilities: list[CapabilitySpec]
    dependencies: list[str]
    permissions_required: list[str]
    resource_limits: dict[str, Any]
    state_schema: str
    composable: bool
    lifecycle: Lifecycle = Lifecycle.INSTALLED
    layout: LayoutRect = field(default_factory=LayoutRect)
    split_from_app: bool = False
    state: dict[str, Any] = field(default_factory=dict)
    event_subscriptions: list[str] = field(default_factory=list)
    interface_version: str = "1.0"


@dataclass
class ApplicationRecord:
    app_id: str
    name: str
    version: str
    developer: str
    signature: str
    modules: list[str]
    traditional_window_ok: bool = True
    decomposable: bool = True


@dataclass
class CompositionRecord:
    composition_id: str
    version: str
    members: list[str]
    edges: list[dict[str, Any]]
    workspace_id: str
    auth_grants: dict[str, list[str]]
    config: dict[str, Any] = field(default_factory=dict)
    nested_of: str | None = None
    child_compositions: list[str] = field(default_factory=list)
    uec_subject_id: str | None = None
    ephemeral: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkspaceRecord:
    workspace_id: str
    name: str
    composition_id: str | None
    layouts: dict[str, LayoutRect]
    saved_at: str | None = None
