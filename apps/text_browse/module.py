from __future__ import annotations

from pathlib import Path
from typing import Any

from fabric.errors import PermissionDenied
from fabric.runtime import FabricRuntime, content_digest
from fabric.types import ModuleRecord, PermissionKind


FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def browse_text(runtime: FabricRuntime, mod: ModuleRecord, payload: Any) -> dict[str, Any]:
    """Read an authorized fixture text file and return real content + digest."""
    name = str(payload.get("name", "sample.txt"))
    if "/" in name or ".." in name or name.startswith("."):
        raise PermissionDenied("path traversal rejected")
    path = (FIXTURES / name).resolve()
    if not str(path).startswith(str(FIXTURES.resolve())):
        raise PermissionDenied("escape from fixtures rejected")
    resource = f"file:fixtures/{name}"
    runtime.permissions.check(runtime.subject_of(mod.module_id), resource, PermissionKind.READ)
    text = path.read_text(encoding="utf-8")
    digest = content_digest(text)
    mod.state["last_name"] = name
    mod.state["last_digest"] = digest
    mod.state["last_chars"] = len(text)
    return {
        "name": name,
        "text": text,
        "digest": digest,
        "chars": len(text),
        "module_id": mod.module_id,
        "runtime_tier": "host-bridge",
    }


def emit_digest(runtime: FabricRuntime, mod: ModuleRecord, payload: Any) -> dict[str, Any]:
    """Emit previously browsed content for dataflow (must still hold grants)."""
    resource = str(
        payload.get("resource") or f"file:fixtures/{mod.state.get('last_name', '')}"
    )
    runtime.permissions.check(
        runtime.subject_of(mod.module_id), resource, PermissionKind.DATAFLOW
    )
    if "last_digest" not in mod.state or "last_name" not in mod.state:
        raise PermissionDenied("no browsed content available")
    text = None
    if payload.get("include_text"):
        runtime.permissions.check(
            runtime.subject_of(mod.module_id), resource, PermissionKind.READ
        )
        text = (FIXTURES / mod.state["last_name"]).read_text(encoding="utf-8")
    return {
        "digest": mod.state["last_digest"],
        "name": mod.state.get("last_name"),
        "chars": mod.state.get("last_chars"),
        "text": text,
        "resource": resource,
    }
