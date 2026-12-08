"""NEXUS PROBATIO — formal composition authority & information-flow research.

Research branch only. Does not claim Native PASS or mathematical completeness.
"""

from .authority import AuthContext, DualPlaneDecision, decide
from .algebra import PermissionTerm, compose_intersect, no_expansion
from .provenance import ProvenanceGraph, ProvenanceNode
from .revocation import RevocationEvent, propagate_revocation
from .state_machine import CompositionSM, SMError, Transition

PROBATIO_VERSION = "0.1.0-nexus"

__all__ = [
    "PROBATIO_VERSION",
    "AuthContext",
    "DualPlaneDecision",
    "decide",
    "PermissionTerm",
    "compose_intersect",
    "no_expansion",
    "ProvenanceGraph",
    "ProvenanceNode",
    "RevocationEvent",
    "propagate_revocation",
    "CompositionSM",
    "SMError",
    "Transition",
]
