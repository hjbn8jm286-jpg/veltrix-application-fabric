from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .contract import CapabilityContract
from .typesys import contracts_compatible


@dataclass
class NegotiationRequest:
    producer: CapabilityContract
    consumer: CapabilityContract
    subject_authenticated: bool
    composition_id: str
    host_allows: bool
    prisma_allows: bool | None
    resource_ok: bool
    dependency_ok: bool
    restricted_mode_allowed: bool = False


@dataclass
class NegotiationResult:
    accepted: bool
    mode: str  # full|restricted|denied
    reasons: list[str] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)


def negotiate(req: NegotiationRequest) -> NegotiationResult:
    reasons: list[str] = []
    if not req.subject_authenticated:
        return NegotiationResult(False, "denied", ["unauthenticated"])
    if not contracts_compatible(req.producer, req.consumer):
        reasons.append("type_or_version_or_sensitivity_incompatible")
    if not req.host_allows or req.prisma_allows is not True:
        reasons.append("dual_plane_auth_failed")
    if not req.resource_ok:
        reasons.append("resource_requirements")
    if not req.dependency_ok:
        reasons.append("dependency_unsatisfied")
    evidence = {
        "composition_id": req.composition_id,
        "producer": req.producer.capability_id,
        "consumer": req.consumer.capability_id,
    }
    if reasons:
        if req.restricted_mode_allowed and "dual_plane_auth_failed" not in reasons:
            # Restricted only when auth OK but soft constraints fail — still deny dual-plane miss
            soft = [r for r in reasons if r != "dual_plane_auth_failed"]
            if soft and "dual_plane_auth_failed" not in reasons:
                return NegotiationResult(True, "restricted", soft, evidence)
        return NegotiationResult(False, "denied", reasons, evidence)
    return NegotiationResult(True, "full", [], evidence)
