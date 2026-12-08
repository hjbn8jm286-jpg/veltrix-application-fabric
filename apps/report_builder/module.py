from __future__ import annotations

import json
from typing import Any

from fabric.runtime import FabricRuntime, content_digest
from fabric.types import ModuleRecord, PermissionKind


def build(runtime: FabricRuntime, mod: ModuleRecord, payload: Any) -> dict[str, Any]:
    """Build a real verification report from upstream verify results (no presets)."""
    resource = str(payload["resource"])
    runtime.permissions.check(
        runtime.subject_of(mod.module_id), resource, PermissionKind.READ
    )
    digest = payload.get("digest")
    text = payload.get("text")
    ok = payload.get("ok")
    score = payload.get("analysis_score")
    if digest is None and text is not None:
        digest = content_digest(str(text))
    if ok is None and text is not None and digest is not None:
        ok = content_digest(str(text)) == digest
    report = {
        "schema": "FabricVerifyReport.v1",
        "resource": resource,
        "name": payload.get("name"),
        "ok": bool(ok),
        "digest": digest,
        "analysis_score": score,
        "producer": mod.module_id,
        "upstream": {
            k: payload.get(k)
            for k in ("verify_result",)
            if payload.get(k) is not None
        },
        "simulated": False,
    }
    body = json.dumps(report, sort_keys=True, ensure_ascii=False)
    report_digest = content_digest(body)
    report["report_digest"] = report_digest
    mod.state["last_report_digest"] = report_digest
    mod.state["last_ok"] = report["ok"]
    mod.state["ephemeral_last_body_chars"] = len(body)
    # Register derived artifact with explicit readers only.
    artifact_id = f"report:{report_digest[:16]}"
    runtime.coordinator.register_derived(
        artifact_id,
        source_resource=resource,
        producer=mod.module_id,
        digest=report_digest,
        readers=[runtime.subject_of(mod.module_id), mod.module_id],
    )
    runtime.permissions.grant(
        runtime.subject_of(mod.module_id),
        f"derived:{artifact_id}",
        ["read"],
    )
    report["artifact_id"] = artifact_id
    return report
