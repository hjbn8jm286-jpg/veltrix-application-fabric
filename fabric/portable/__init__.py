"""Portable Application Fabric composition core.

Business semantics reused from COMPOSITIO (modules, grants, graph, pipeline).
Host and Native adapters sit outside this package.
"""

from fabric.composition import CompositionCoordinator
from fabric.manifest import validate_app_manifest, validate_module_manifest
from fabric.permission import PermissionService
from fabric.types import (
    CapabilitySpec,
    CompositionRecord,
    LayoutRect,
    Lifecycle,
    ModuleRecord,
    PermissionKind,
    WorkspaceRecord,
)

PORTABLE_CORE_VERSION = "0.3.0-nativitas"
RUNTIME_CONTRACT = {
    "composition": "portable",
    "permissions_api": "portable_calls_adapter",
    "state_api": "portable_calls_adapter",
    "host_adapter": "fabric.adapters.host",
    "native_adapter": "fabric.adapters.native",
}

__all__ = [
    "PORTABLE_CORE_VERSION",
    "RUNTIME_CONTRACT",
    "CompositionCoordinator",
    "PermissionService",
    "CapabilitySpec",
    "CompositionRecord",
    "LayoutRect",
    "Lifecycle",
    "ModuleRecord",
    "PermissionKind",
    "WorkspaceRecord",
    "validate_app_manifest",
    "validate_module_manifest",
]
