"""COMPOSITIO UNIVERSALIS — dynamic composition protocol research.

Does not elevate formal security baseline. Native PASS not claimed.
"""

from .contract import CapabilityContract, Sensitivity
from .negotiate import NegotiationRequest, NegotiationResult, negotiate
from .versioned_graph import VersionedComposition
from .transaction import CompositionTxn, TxnError
from .hot_replace import HotReplacePlan, hot_replace
from .formal_sm import DynPhase, DynTransition, DynamicCompositionSM

UNIVERSALIS_VERSION = "0.1.0-maxima-iv"

__all__ = [
    "UNIVERSALIS_VERSION",
    "CapabilityContract",
    "Sensitivity",
    "NegotiationRequest",
    "NegotiationResult",
    "negotiate",
    "VersionedComposition",
    "CompositionTxn",
    "TxnError",
    "HotReplacePlan",
    "hot_replace",
    "DynPhase",
    "DynTransition",
    "DynamicCompositionSM",
]
