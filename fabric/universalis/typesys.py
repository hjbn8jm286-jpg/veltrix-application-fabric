from __future__ import annotations

from .contract import CapabilityContract, sensitivity_ok
from fabric.compat import version_in_range


_TYPE_ALIASES = {
    ("TextDocument", "VerifyRequest"),
    ("TextDigest", "VerifyRequest"),
    ("VerifyResult", "ReportRequest"),
    ("TextDocument", "ReportRequest"),
}


def types_compatible(out_t: str, in_t: str) -> bool:
    if out_t == in_t or in_t == "any" or out_t == "any":
        return True
    return (out_t, in_t) in _TYPE_ALIASES


def contracts_compatible(producer: CapabilityContract, consumer: CapabilityContract) -> bool:
    """Type+version+sensitivity compatibility — does NOT imply auth compatibility."""
    if not version_in_range(producer.interface_version, consumer.compatible_range):
        return False
    if not types_compatible(producer.output_type, consumer.input_type):
        return False
    if not sensitivity_ok(producer.sensitivity, consumer.sensitivity):
        return False
    return True
