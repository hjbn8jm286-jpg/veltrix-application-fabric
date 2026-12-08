#!/usr/bin/env python3
"""Generate signed application/module manifests for FOUNDATIO/COMPOSITIO apps."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fabric.identity import IdentityService  # noqa: E402
from fabric.manifest import sign_module_dict  # noqa: E402

DEMO_SECRET = bytes.fromhex("11" * 32)


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sign_app(identity: IdentityService, app_id: str, name: str, modules: list[str]) -> dict:
    body = {
        "app_id": app_id,
        "name": name,
        "version": "0.2.0",
        "developer": "veltrix.fabric.tests",
        "modules": modules,
    }
    return {
        **body,
        "signature": identity.sign_manifest(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode(),
            "veltrix.fabric.tests",
        ),
        "traditional_window_ok": True,
        "decomposable": True,
    }


def enrich_caps(caps: list[dict]) -> list[dict]:
    out = []
    for c in caps:
        item = dict(c)
        item.setdefault("capability_id", f"cap.{item['name']}")
        item.setdefault("interface_version", "1.0")
        item.setdefault("compatible_range", ">=1.0,<2.0")
        item.setdefault("error_states", ["timeout", "denied", "crash", "incompatible"])
        item.setdefault("resource_limits", {"cpu_ms": 100})
        out.append(item)
    return out


def main() -> None:
    identity = IdentityService(DEMO_SECRET)

    text_mod = sign_module_dict(
        {
            "module_id": "mod.text.browse",
            "app_id": "app.text.browse",
            "version": "0.2.0",
            "interface_version": "1.0",
            "developer": "veltrix.fabric.tests",
            "capabilities": enrich_caps(
                [
                    {
                        "name": "browse",
                        "input_type": "BrowseRequest",
                        "output_type": "TextDocument",
                        "permissions": ["read", "file"],
                        "timeout_ms": 2000,
                        "side_effects": ["update_module_state"],
                    },
                    {
                        "name": "emit",
                        "input_type": "EmitRequest",
                        "output_type": "TextDigest",
                        "permissions": ["dataflow", "read"],
                        "timeout_ms": 2000,
                        "side_effects": [],
                    },
                ]
            ),
            "dependencies": [],
            "permissions_required": ["read", "file", "dataflow"],
            "resource_limits": {"max_file_bytes": 65536, "cpu_ms": 100},
            "state_schema": "ModuleState.v1",
            "composable": True,
        },
        identity,
    )

    verify_mod = sign_module_dict(
        {
            "module_id": "mod.integrity.verify",
            "app_id": "app.integrity.verify",
            "version": "0.2.0",
            "interface_version": "1.0",
            "developer": "veltrix.fabric.tests",
            "capabilities": enrich_caps(
                [
                    {
                        "name": "ingest",
                        "input_type": "VerifyRequest",
                        "output_type": "VerifyResult",
                        "permissions": ["read", "execute", "dataflow"],
                        "timeout_ms": 2000,
                        "side_effects": ["update_module_state"],
                    },
                    {
                        "name": "verify",
                        "input_type": "VerifyRequest",
                        "output_type": "VerifyResult",
                        "permissions": ["execute"],
                        "timeout_ms": 2000,
                        "side_effects": [],
                    },
                ]
            ),
            "dependencies": [],
            "permissions_required": ["read", "execute", "dataflow"],
            "resource_limits": {"cpu_ms": 100},
            "state_schema": "ModuleState.v1",
            "composable": True,
        },
        identity,
    )

    report_mod = sign_module_dict(
        {
            "module_id": "mod.report.builder",
            "app_id": "app.report.builder",
            "version": "0.2.0",
            "interface_version": "1.0",
            "developer": "veltrix.fabric.tests",
            "capabilities": enrich_caps(
                [
                    {
                        "name": "build",
                        "input_type": "ReportRequest",
                        "output_type": "VerifyReport",
                        "permissions": ["read", "execute", "write"],
                        "timeout_ms": 2000,
                        "side_effects": ["update_module_state", "emit_report"],
                    }
                ]
            ),
            "dependencies": [],
            "permissions_required": ["read", "execute"],
            "resource_limits": {"cpu_ms": 100, "max_report_bytes": 65536},
            "state_schema": "ModuleState.v1",
            "composable": True,
        },
        identity,
    )

    # Intentionally incompatible module for rejection tests (interface 2.0).
    bad_mod = sign_module_dict(
        {
            "module_id": "mod.incompatible.v2",
            "app_id": "app.incompatible.v2",
            "version": "2.0.0",
            "interface_version": "2.0",
            "developer": "veltrix.fabric.tests",
            "capabilities": enrich_caps(
                [
                    {
                        "name": "ingest",
                        "input_type": "VerifyRequest",
                        "output_type": "VerifyResult",
                        "permissions": ["read", "execute"],
                        "timeout_ms": 2000,
                        "side_effects": [],
                        "interface_version": "2.0",
                        "compatible_range": ">=2.0,<3.0",
                    }
                ]
            ),
            "dependencies": [],
            "permissions_required": ["read", "execute"],
            "resource_limits": {"cpu_ms": 100},
            "state_schema": "ModuleState.v1",
            "composable": True,
        },
        identity,
    )

    write(ROOT / "apps/text_browse/manifest.app.json", sign_app(identity, "app.text.browse", "Text Browse", ["mod.text.browse"]))
    write(ROOT / "apps/text_browse/manifest.module.json", text_mod)
    write(ROOT / "apps/integrity_verify/manifest.app.json", sign_app(identity, "app.integrity.verify", "Integrity Verify", ["mod.integrity.verify"]))
    write(ROOT / "apps/integrity_verify/manifest.module.json", verify_mod)
    write(ROOT / "apps/report_builder/manifest.app.json", sign_app(identity, "app.report.builder", "Report Builder", ["mod.report.builder"]))
    write(ROOT / "apps/report_builder/manifest.module.json", report_mod)
    write(ROOT / "apps/incompatible_v2/manifest.module.json", bad_mod)
    write(ROOT / "apps/incompatible_v2/manifest.app.json", sign_app(identity, "app.incompatible.v2", "Incompatible V2", ["mod.incompatible.v2"]))
    write(
        ROOT / "manifests/demo_identity.json",
        {
            "note": "Host-bridge demo HMAC secret only. Not Native V-ID. Not production.",
            "secret_hex": DEMO_SECRET.hex(),
            "runtime_tier": "host-bridge",
            "fabric_phase": "COMPOSITIO",
        },
    )
    print("manifests signed")


if __name__ == "__main__":
    main()
