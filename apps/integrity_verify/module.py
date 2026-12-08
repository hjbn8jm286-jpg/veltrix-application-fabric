from __future__ import annotations

from typing import Any

from fabric.runtime import FabricRuntime, content_digest
from fabric.types import ModuleRecord, PermissionKind


def ingest(runtime: FabricRuntime, mod: ModuleRecord, payload: Any) -> dict[str, Any]:
    """Receive authorized text/digest payload and compute real SHA-256 verification."""
    resource = str(payload["resource"])
    runtime.permissions.check(
        runtime.subject_of(mod.module_id), resource, PermissionKind.READ
    )
    text = str(payload.get("text", ""))
    expected = payload.get("digest")
    actual = content_digest(text)
    ok = expected is None or expected == actual
    mod.state["last_ok"] = ok
    mod.state["last_actual"] = actual
    mod.state["last_expected"] = expected
    mod.state["last_resource"] = resource
    # Deterministic analysis: length class + nibble histogram checksum.
    hist = [0] * 16
    for ch in text.encode("utf-8"):
        hist[ch >> 4] += 1
        hist[ch & 0x0F] += 1
    score = sum((i + 1) * v for i, v in enumerate(hist))
    return {
        "ok": ok,
        "actual_digest": actual,
        "expected_digest": expected,
        "analysis_score": score,
        "chars": len(text),
        "module_id": mod.module_id,
        "runtime_tier": "host-bridge",
        "simulated": False,
    }


def verify_only(runtime: FabricRuntime, mod: ModuleRecord, payload: Any) -> dict[str, Any]:
    resource = str(payload["resource"])
    runtime.permissions.check(
        runtime.subject_of(mod.module_id), resource, PermissionKind.EXECUTE
    )
    actual = content_digest(str(payload.get("text", "")))
    expected = payload.get("digest")
    return {"ok": expected == actual, "actual_digest": actual}
