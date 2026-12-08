from __future__ import annotations

"""Prisma SOVEREIGN integration adapter for Application Fabric.

Host COMPOSITIO JSON (PrismaLikeStore) remains available for regression.
Phase 3A wires real SOVEREIGN via fabric-prisma + PrismaLiveStore.
Native EL0 Prisma remains BLOCKED under current disk/QEMU/soak gates.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .prisma_live import PRISMA_ADAPTER, PRISMA_COMMIT, resolve_fabric_prisma_bin


@dataclass
class PrismaIntegrationStatus:
    host_json_candidates: str = "PASS"
    prisma_sovereign_import: str = "PARTIAL"
    native_el0: str = "BLOCKED"
    notes: list[str] | None = None


def probe_prisma_trees() -> dict[str, Any]:
    pin_path = Path(
        "/Users/dangzihao/Veltrix-Application-Fabric/deps/prisma-sovereign-57c5aa9"
    )
    candidates = [
        pin_path / "prisma-core",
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

    binary_ok = False
    binary_path = None
    binary_err = None
    try:
        binary_path = str(resolve_fabric_prisma_bin())
        binary_ok = True
    except Exception as exc:  # noqa: BLE001
        binary_err = str(exc)

    sovereign = "WIRED" if pin_path.exists() and binary_ok else "PARTIAL"
    status = PrismaIntegrationStatus(
        prisma_sovereign_import=sovereign if sovereign == "WIRED" else "PARTIAL",
        notes=[
            f"Pinned SOVEREIGN commit={PRISMA_COMMIT}",
            f"Identity adapter={PRISMA_ADAPTER} (not Native V-ID)",
            "Host *.prisma JSON candidates retained for FOUNDATIO/COMPOSITIO regression.",
            "Real Container create/put/get/grant/revoke/project via fabric-prisma.",
            "Native Prisma EL0 remains BLOCKED (disk + active soak/QEMU).",
            "Freeze sources under deps/ are read-only path deps; not modified.",
        ],
    )
    return {
        "status": status.__dict__,
        "trees": found,
        "objects_supported_host": [
            "Composition.prisma",
            "Workspace.prisma",
            "ModuleState.prisma",
        ],
        "objects_supported_sovereign": [
            "Composition",
            "Workspace",
            "Module State",
            "Capability Reference",
            "Dependency Graph",
            "Authorization Reference",
            "Layout",
            "Execution Evidence",
        ],
        "sovereign_api": sovereign,
        "pin_commit": PRISMA_COMMIT,
        "fabric_prisma_bin": binary_path,
        "fabric_prisma_error": binary_err,
        "adapter": PRISMA_ADAPTER,
    }
