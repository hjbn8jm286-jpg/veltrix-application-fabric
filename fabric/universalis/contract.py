from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Sensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"
    SECRET = "secret"


# Higher index = more sensitive; conversion must not downgrade without explicit rule.
_SENS_RANK = {
    Sensitivity.PUBLIC: 0,
    Sensitivity.INTERNAL: 1,
    Sensitivity.RESTRICTED: 2,
    Sensitivity.SECRET: 3,
}


@dataclass(frozen=True)
class CapabilityContract:
    """UECS-style typed capability — not string-name equality."""

    capability_id: str
    interface_version: str
    input_type: str
    output_type: str
    preconditions: tuple[str, ...] = ()
    auth_requirements: tuple[str, ...] = ("read",)
    resource_limits: tuple[tuple[str, Any], ...] = ()
    side_effects: tuple[str, ...] = ()
    failure_modes: tuple[str, ...] = ("timeout", "denied", "crash")
    evidence_required: tuple[str, ...] = ()
    sensitivity: Sensitivity = Sensitivity.INTERNAL
    compatible_range: str = ">=1.0,<2.0"


def sensitivity_ok(src: Sensitivity, dst: Sensitivity) -> bool:
    """Type/flow may proceed only if destination is at least as protective."""
    return _SENS_RANK[dst] >= _SENS_RANK[src]
