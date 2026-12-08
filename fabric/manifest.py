from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import ManifestError
from .identity import IdentityService
from .types import ApplicationRecord, CapabilitySpec, ModuleRecord


REQUIRED_MODULE_FIELDS = (
    "module_id",
    "app_id",
    "version",
    "developer",
    "signature",
    "capabilities",
    "dependencies",
    "permissions_required",
    "resource_limits",
    "state_schema",
    "composable",
)


def canonical_bytes(payload: dict[str, Any]) -> bytes:
    body = {k: v for k, v in payload.items() if k != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":")).encode()


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise ManifestError(f"unreadable manifest: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError(f"manifest root must be object: {path}")
    return data


def validate_module_manifest(
    data: dict[str, Any], identity: IdentityService, *, verify_sig: bool = True
) -> ModuleRecord:
    missing = [f for f in REQUIRED_MODULE_FIELDS if f not in data]
    if missing:
        raise ManifestError(f"missing fields: {missing}")
    if not isinstance(data["module_id"], str) or not data["module_id"]:
        raise ManifestError("module_id must be non-empty string")
    if ".." in data["module_id"] or "/" in data["module_id"]:
        raise ManifestError("module_id path traversal rejected")
    caps_raw = data["capabilities"]
    if not isinstance(caps_raw, list) or not caps_raw:
        raise ManifestError("capabilities must be non-empty list")
    caps: list[CapabilitySpec] = []
    for c in caps_raw:
        if not isinstance(c, dict) or "name" not in c:
            raise ManifestError("invalid capability entry")
        limits = c.get("resource_limits") or {}
        if not isinstance(limits, dict):
            raise ManifestError("capability.resource_limits must be object")
        caps.append(
            CapabilitySpec(
                name=str(c["name"]),
                input_type=str(c.get("input_type", "any")),
                output_type=str(c.get("output_type", "any")),
                permissions=tuple(c.get("permissions", [])),
                timeout_ms=int(c.get("timeout_ms", 5000)),
                side_effects=tuple(c.get("side_effects", [])),
                capability_id=str(c.get("capability_id") or c["name"]),
                interface_version=str(c.get("interface_version", "1.0")),
                resource_limits=tuple(sorted(limits.items())),
                error_states=tuple(
                    c.get("error_states")
                    or ("timeout", "denied", "crash", "incompatible")
                ),
                compatible_range=str(c.get("compatible_range", ">=1.0,<2.0")),
            )
        )
    if verify_sig:
        ok = identity.verify_signature(
            canonical_bytes(data), str(data["developer"]), str(data["signature"])
        )
        if not ok:
            raise ManifestError("forged or invalid module signature")
    # Declared permissions do not auto-grant.
    return ModuleRecord(
        module_id=str(data["module_id"]),
        app_id=str(data["app_id"]),
        version=str(data["version"]),
        developer=str(data["developer"]),
        signature=str(data["signature"]),
        capabilities=caps,
        dependencies=list(data.get("dependencies", [])),
        permissions_required=list(data.get("permissions_required", [])),
        resource_limits=dict(data.get("resource_limits", {})),
        state_schema=str(data.get("state_schema", "ModuleState.v1")),
        composable=bool(data.get("composable", True)),
        interface_version=str(data.get("interface_version", "1.0")),
    )


def validate_app_manifest(data: dict[str, Any]) -> ApplicationRecord:
    for key in ("app_id", "name", "version", "developer", "signature", "modules"):
        if key not in data:
            raise ManifestError(f"app manifest missing {key}")
    if not isinstance(data["modules"], list):
        raise ManifestError("app modules must be list")
    return ApplicationRecord(
        app_id=str(data["app_id"]),
        name=str(data["name"]),
        version=str(data["version"]),
        developer=str(data["developer"]),
        signature=str(data["signature"]),
        modules=[str(x) for x in data["modules"]],
        traditional_window_ok=bool(data.get("traditional_window_ok", True)),
        decomposable=bool(data.get("decomposable", True)),
    )


def sign_module_dict(data: dict[str, Any], identity: IdentityService) -> dict[str, Any]:
    out = dict(data)
    out["signature"] = identity.sign_manifest(
        canonical_bytes(out), str(out["developer"])
    )
    return out
