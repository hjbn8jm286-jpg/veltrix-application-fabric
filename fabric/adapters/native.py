from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from fabric.native_matrix import build_native_interface_matrix, resource_gate


@dataclass
class NativeAdapter:
    """VOS native adapter scaffold.

    Phase 3B only. Must not claim PASS while resource gate is BLOCKED.
    Must not run host Python SHA-256 and label the result Native PASS.
    """

    service_name: str = "veltrix.application_fabric"
    status: str = "BLOCKED"
    reasons: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        gate = resource_gate()
        self.status = gate["phase3b_native_el0"]
        self.reasons = list(gate.get("block_reasons", []))

    @property
    def tier(self) -> str:
        return "vos-native"

    def readiness(self) -> dict[str, Any]:
        matrix = build_native_interface_matrix()
        return {
            "tier": self.tier,
            "service_candidate": self.service_name,
            "status": self.status,
            "reasons": self.reasons,
            "abi_policy": "do_not_allocate_global_sysops_without_coordination",
            "kernel_policy": "composition_stays_in_userspace",
            "el0_modules_planned": [
                "text_browse",
                "integrity_verify",
                "report_builder",
            ],
            "matrix_summary": {
                "phase3b": matrix["phase3b"],
                "interface_count": len(matrix["interfaces"]),
            },
            "production_clearance": False,
            "live_market": 0,
        }
