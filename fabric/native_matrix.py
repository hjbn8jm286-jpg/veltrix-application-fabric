from __future__ import annotations

"""Probe actual VOS / CONVERGENTIA trees for Application Fabric native readiness.

Honesty rule: presence of source files ≠ EL0 acceptance. Do not assume historical
architecture docs mean current ABI is complete.
"""

import shutil
from pathlib import Path
from typing import Any


GENESIS_NATIVE = Path("/Users/dangzihao/Veltrix-Genesis-Day/Veltrix-Native")
CONV_NATIVE = Path("/Users/dangzihao/Veltrix-CONVERGENTIA/Veltrix-Native")
CONV_PINS = Path("/Users/dangzihao/Veltrix-CONVERGENTIA/pins/SOURCES.json")
PRISMA = Path("/Users/dangzihao/Veltrix-Prisma")
UNIVERSALIS = Path("/Users/dangzihao/Veltrix-Universalis")


def _exists(*parts: str | Path) -> bool:
    return Path(*parts).exists() if len(parts) > 1 else Path(parts[0]).exists()


def _file(path: Path) -> dict[str, Any]:
    return {
        "path": str(path),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
    }


def resource_gate() -> dict[str, Any]:
    usage = shutil.disk_usage("/Users/dangzihao")
    free_gi = usage.free / (1024**3)
    qemu = _pgrep_count("qemu-system-aarch64")
    soak = _pgrep_count("vigilia_soak")
    blocked = free_gi < 40.0 or qemu > 0 or soak > 0
    return {
        "free_gi": round(free_gi, 2),
        "used_pct": round(100 * usage.used / usage.total, 1),
        "qemu_system_aarch64": qemu,
        "vmail_soak_procs": soak,
        "phase3b_native_el0": "BLOCKED" if blocked else "CLEAR",
        "block_reasons": [
            *(["disk_pressure_<40Gi"] if free_gi < 40.0 else []),
            *(["active_qemu"] if qemu > 0 else []),
            *(["active_vmail_soak"] if soak > 0 else []),
        ],
    }


def _pgrep_count(needle: str) -> int:
    import subprocess

    try:
        proc = subprocess.run(
            ["ps", "-ax", "-o", "command="],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return -1
    return sum(1 for line in proc.stdout.splitlines() if needle in line)


def build_native_interface_matrix() -> dict[str, Any]:
    gate = resource_gate()
    interfaces = [
        {
            "name": "V-Kernel",
            "evidence": _file(GENESIS_NATIVE / "kernel"),
            "status": "PRESENT" if (GENESIS_NATIVE / "kernel").exists() else "NOT_FOUND",
            "fabric_use": "do_not_embed_composition_in_kernel",
        },
        {
            "name": "EL0",
            "evidence": {
                "userspace_genesis": (GENESIS_NATIVE / "userspace").exists(),
                "userspace_convergentia": (CONV_NATIVE / "userspace").exists(),
            },
            "status": "PRESENT_HOST_TREES",
            "acceptance": gate["phase3b_native_el0"],
        },
        {
            "name": "V-IPC",
            "evidence": {
                "named_v_ipc_docs": False,
                "note": "No V-IPC path/string hit under Genesis-Day tip; do not invent ABI.",
            },
            "status": "UNVERIFIED_ON_GENESIS_TIP",
        },
        {
            "name": "V-SHM",
            "evidence": {
                "vshm_transport_md": _file(GENESIS_NATIVE / "VSHM_NETWORK_TRANSPORT.md"),
                "u_shm_client": _file(
                    GENESIS_NATIVE / "userspace/apps/src/u_shm_client.rs"
                ),
                "u_shm_server": _file(
                    GENESIS_NATIVE / "userspace/apps/src/u_shm_server.rs"
                ),
            },
            "status": "PRESENT_PARTIAL",
        },
        {
            "name": "Capability",
            "evidence": {
                "convergentia_identity_doc": _file(
                    Path("/Users/dangzihao/Veltrix-CONVERGENTIA/docs/IDENTITY-CAPABILITY.md")
                ),
            },
            "status": "DOCUMENTED_HOST",
            "note": "Reuse VOS Capability; do not invent second authority",
        },
        {
            "name": "V-Permission",
            "evidence": {"named_source_hit_genesis": False},
            "status": "UNVERIFIED_AS_NAMED_COMPONENT",
        },
        {
            "name": "V-Package",
            "evidence": {
                "horizon_hd_package_reports": (
                    CONV_NATIVE / "reports/horizon-hd-package"
                ).exists()
            },
            "status": "EVIDENCE_PARTIAL",
        },
        {
            "name": "V-Event",
            "evidence": {"named_source_hit_genesis": False},
            "status": "UNVERIFIED_AS_NAMED_COMPONENT",
        },
        {
            "name": "V-Theme",
            "evidence": {"named_source_hit_genesis": False},
            "status": "UNVERIFIED_AS_NAMED_COMPONENT",
        },
        {
            "name": "v_desktop",
            "evidence": {
                "genesis": _file(GENESIS_NATIVE / "userspace/apps/src/v_desktop.rs"),
                "convergentia": _file(CONV_NATIVE / "userspace/apps/src/v_desktop.rs"),
            },
            "status": "PRESENT_SOURCE",
            "wired_to_fabric": False,
        },
        {
            "name": "Prisma native service",
            "evidence": {
                "svc_prisma": _file(CONV_NATIVE / "userspace/apps/src/svc_prisma.rs"),
                "abi_prisma": 4,
                "pins": str(CONV_PINS),
            },
            "status": "PRESENT_ON_CONVERGENTIA",
            "fabric_host_phase3a": "WIRED_VIA_fabric-prisma",
            "fabric_native_phase3b": gate["phase3b_native_el0"],
        },
        {
            "name": "V-ID",
            "evidence": {
                "prisma_docs_native_vid": (
                    PRISMA / "docs/NATIVE-VID-SPEC.md"
                ).exists()
                or (UNIVERSALIS / "docs/NATIVE-VID-SPEC.md").exists(),
            },
            "status": "SPEC_PARTIAL",
            "fabric_identity_level": "test-not-vid",
        },
        {
            "name": "UNIVERSALIS UEC/UECS",
            "evidence": {
                "universalis_tree": UNIVERSALIS.exists(),
                "head_note": "Host UNIVERSALIS pins via CONVERGENTIA SOURCES.json",
            },
            "status": "PRESENT_ECOSYSTEM",
        },
    ]
    return {
        "resource_gate": gate,
        "trees": {
            "genesis_native": str(GENESIS_NATIVE),
            "convergentia_native": str(CONV_NATIVE),
            "convergentia_pins": str(CONV_PINS),
            "prisma": str(PRISMA),
            "universalis": str(UNIVERSALIS),
        },
        "interfaces": interfaces,
        "production_clearance": False,
        "live_market": 0,
        "phase3b": gate["phase3b_native_el0"],
    }
