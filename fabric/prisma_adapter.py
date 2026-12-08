from __future__ import annotations

"""Prisma SOVEREIGN integration adapter for Application Fabric.

Does NOT vendor or reimplement prisma-core. Host COMPOSITIO still uses
PrismaLikeStore JSON candidates. Real SOVEREIGN wiring is PARTIAL/BLOCKED
until Native/disk conditions allow and a pinned API is verified.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class PrismaIntegrationStatus:
    host_json_candidates: str = "PASS"
    prisma_sovereign_import: str = "PARTIAL"
    native_el0: str = "BLOCKED"
    notes: list[str] | None = None


def probe_prisma_trees() -> dict[str, Any]:
    candidates = [
        Path("/Users/dangzihao/Veltrix-Prisma/prisma-core"),
        Path("/Users/dangzihao/Veltrix-Universalis/prisma-core"),
    ]
    found = []
    for p in candidates:
        found.append(
            {
                "path": str(p),
                "exists": p.exists(),
                "lib_rs": (p / "src" / "lib.rs").exists() if p.exists() else False,
            }
        )
    # Attempt import of nothing; Fabric must not depend on compiling Rust here.
    status = PrismaIntegrationStatus(
        notes=[
            "Fabric persists Composition/Workspace/ModuleState as host *.prisma JSON.",
            "No prisma-core source is copied into this repository.",
            "SOVEREIGN create/grant/revoke/restore not invoked in COMPOSITIO 0.2.0 host suite.",
            "Native Prisma EL0 remains BLOCKED (disk + active soak/QEMU).",
        ]
    )
    return {
        "status": status.__dict__,
        "trees": found,
        "objects_supported_host": [
            "Composition.prisma",
            "Workspace.prisma",
            "ModuleState.prisma",
        ],
        "sovereign_api": "NOT_WIRED",
    }
