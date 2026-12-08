from __future__ import annotations

from dataclasses import dataclass, field

from .provenance import ProvenanceGraph


@dataclass(frozen=True)
class RevocationEvent:
    subject: str
    resource: str  # may match source node_id or resource label
    generation: int
    kind: str = "direct"  # direct|indirect|partial|module_exit|reconnect


@dataclass
class PropagationResult:
    blocked_nodes: set[str] = field(default_factory=set)
    cancelled_ops: set[str] = field(default_factory=set)
    cache_invalidations: set[str] = field(default_factory=set)
    note: str = (
        "Does not claw back already lawfully disclosed plaintext or offline copies."
    )


def propagate_revocation(
    graph: ProvenanceGraph,
    event: RevocationEvent,
    *,
    pending_ops: set[str] | None = None,
    caches: set[str] | None = None,
) -> PropagationResult:
    """Block all descendants of matching sources for the subject.

    Multi-source derived nodes are blocked if *any* necessary source is revoked
    (default: all-sources constraint ⇒ revoke of one necessary source blocks).
    """
    pending_ops = pending_ops or set()
    caches = caches or set()
    blocked: set[str] = set()
    for nid, node in graph.nodes.items():
        sources = graph.source_nodes(nid)
        # Match resource against source node ids or meta resource labels.
        hit = False
        for src in sources:
            if src.node_id == event.resource or src.meta.get("resource") == event.resource:
                if src.subject == event.subject or event.subject == "*":
                    hit = True
                    break
            # Also: revoke applies to the subject's access on that resource label.
            if src.meta.get("resource") == event.resource:
                hit = True
                break
        if hit or (
            node.meta.get("resource") == event.resource and node.subject == event.subject
        ):
            # Block node and all descendants that list it as ancestor.
            for cand, cnode in graph.nodes.items():
                if nid in graph.ancestors(cand) or cand == nid:
                    if event.kind == "partial" and cnode.kind == "source":
                        blocked.add(cand)
                    else:
                        blocked.add(cand)
    cancelled = {op for op in pending_ops if any(b in op for b in blocked)}
    invalidated = {c for c in caches if any(b in c for b in blocked)}
    return PropagationResult(
        blocked_nodes=blocked,
        cancelled_ops=cancelled,
        cache_invalidations=invalidated,
    )
