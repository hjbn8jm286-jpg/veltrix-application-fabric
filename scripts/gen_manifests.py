#!/usr/bin/env python3
"""Generate signed application/module manifests for FOUNDATIO test apps."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fabric.identity import IdentityService  # noqa: E402
from fabric.manifest import sign_module_dict  # noqa: E402

# Fixed secret for reproducible host-bridge demos (NOT a production V-ID root).
DEMO_SECRET = bytes.fromhex("11" * 32)


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    identity = IdentityService(DEMO_SECRET)

    text_mod = {
        "module_id": "mod.text.browse",
        "app_id": "app.text.browse",
        "version": "0.1.0",
        "developer": "veltrix.fabric.tests",
        "capabilities": [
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
        ],
        "dependencies": [],
        "permissions_required": ["read", "file", "dataflow"],
        "resource_limits": {"max_file_bytes": 65536, "cpu_ms": 100},
        "state_schema": "ModuleState.v1",
        "composable": True,
    }
    text_mod = sign_module_dict(text_mod, identity)

    verify_mod = {
        "module_id": "mod.integrity.verify",
        "app_id": "app.integrity.verify",
        "version": "0.1.0",
        "developer": "veltrix.fabric.tests",
        "capabilities": [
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
        ],
        "dependencies": [],
        "permissions_required": ["read", "execute", "dataflow"],
        "resource_limits": {"cpu_ms": 100},
        "state_schema": "ModuleState.v1",
        "composable": True,
    }
    verify_mod = sign_module_dict(verify_mod, identity)

    apps = [
        {
            "app_id": "app.text.browse",
            "name": "Text Browse",
            "version": "0.1.0",
            "developer": "veltrix.fabric.tests",
            "signature": identity.sign_manifest(
                json.dumps(
                    {
                        "app_id": "app.text.browse",
                        "name": "Text Browse",
                        "version": "0.1.0",
                        "developer": "veltrix.fabric.tests",
                        "modules": ["mod.text.browse"],
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode(),
                "veltrix.fabric.tests",
            ),
            "modules": ["mod.text.browse"],
            "traditional_window_ok": True,
            "decomposable": True,
        },
        {
            "app_id": "app.integrity.verify",
            "name": "Integrity Verify",
            "version": "0.1.0",
            "developer": "veltrix.fabric.tests",
            "signature": identity.sign_manifest(
                json.dumps(
                    {
                        "app_id": "app.integrity.verify",
                        "name": "Integrity Verify",
                        "version": "0.1.0",
                        "developer": "veltrix.fabric.tests",
                        "modules": ["mod.integrity.verify"],
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode(),
                "veltrix.fabric.tests",
            ),
            "modules": ["mod.integrity.verify"],
            "traditional_window_ok": True,
            "decomposable": True,
        },
    ]

    write(ROOT / "apps/text_browse/manifest.app.json", apps[0])
    write(ROOT / "apps/text_browse/manifest.module.json", text_mod)
    write(ROOT / "apps/integrity_verify/manifest.app.json", apps[1])
    write(ROOT / "apps/integrity_verify/manifest.module.json", verify_mod)
    write(
        ROOT / "manifests/demo_identity.json",
        {
            "note": "Host-bridge demo HMAC secret only. Not Native V-ID. Not production.",
            "secret_hex": DEMO_SECRET.hex(),
            "runtime_tier": "host-bridge",
        },
    )
    print("manifests signed")


if __name__ == "__main__":
    main()
