"""COMPOSITIO ADVERSARIA — recursive/shared/malicious composition security research.

Research branch only. Does not elevate formal security baseline.
"""

from .capability_ctx import CapabilityToken, bind_capability, reuse_forbidden
from .closure import ClosureState, assert_closure
from .concurrent_harness import ConcurrentHarness, HarnessError
from .shared_module import SharedModuleBroker, IsolationError
from .topologies import TopologyKind, build_topology

ADVERSARIA_VERSION = "0.1.0-maxima-iii"

__all__ = [
    "ADVERSARIA_VERSION",
    "CapabilityToken",
    "bind_capability",
    "reuse_forbidden",
    "ClosureState",
    "assert_closure",
    "ConcurrentHarness",
    "HarnessError",
    "SharedModuleBroker",
    "IsolationError",
    "TopologyKind",
    "build_topology",
]
