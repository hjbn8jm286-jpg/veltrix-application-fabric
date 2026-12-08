from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProvenanceNode:
    node_id: str
    kind: str  # source|transform|derived|index|summary|report
    subject: str
    partition: str
    auth_generation: int
    module_id: str | None = None
    parents: list[str] = field(default_factory=list)
    # Public metadata only — never store secret payloads here.
    meta: dict[str, Any] = field(default_factory=dict)


class ProvenanceGraph:
    """Verifiable provenance without becoming a covert channel.

    Unauthorized subjects receive redacted topology: no private node ids,
    no parent edges into invisible partitions, no digests of private bodies.
    """

    PUBLIC_PARTITIONS = frozenset({"public"})

    def __init__(self) -> None:
        self.nodes: dict[str, ProvenanceNode] = {}

    def add(self, node: ProvenanceNode) -> None:
        for p in node.parents:
            if p not in self.nodes:
                raise KeyError(f"missing parent {p}")
        self.nodes[node.node_id] = node

    def ancestors(self, node_id: str) -> set[str]:
        out: set[str] = set()
        stack = [node_id]
        while stack:
            cur = stack.pop()
            if cur in out:
                continue
            out.add(cur)
            stack.extend(self.nodes[cur].parents)
        return out

    def source_nodes(self, node_id: str) -> list[ProvenanceNode]:
        return [
            self.nodes[n]
            for n in self.ancestors(node_id)
            if self.nodes[n].kind == "source"
        ]

    def view_for(
        self,
        subject: str,
        *,
        readable_partitions: set[str],
    ) -> dict[str, Any]:
        """Subject-scoped projection — omit unauthorized nodes entirely."""
        visible = {
            nid: n
            for nid, n in self.nodes.items()
            if n.partition in readable_partitions
            or (n.partition in self.PUBLIC_PARTITIONS)
        }
        # Drop parent edges that point outside the visible set (no inference).
        projected = []
        for n in visible.values():
            projected.append(
                {
                    "node_id": n.node_id,
                    "kind": n.kind,
                    "partition": n.partition,
                    "parents": [p for p in n.parents if p in visible],
                    # Strip potentially sensitive meta for non-owners.
                    "meta": {}
                    if n.subject != subject and n.partition not in self.PUBLIC_PARTITIONS
                    else {
                        k: v
                        for k, v in n.meta.items()
                        if k not in {"digest", "body_len", "secret_hint"}
                        or n.subject == subject
                    },
                }
            )
        return {"subject": subject, "nodes": projected}

    def would_leak_via_counts(
        self,
        subject_low: str,
        readable_low: set[str],
        graph_a: "ProvenanceGraph",
        graph_b: "ProvenanceGraph",
    ) -> bool:
        """True if low views differ solely due to private structure (interference)."""
        va = graph_a.view_for(subject_low, readable_partitions=readable_low)
        vb = graph_b.view_for(subject_low, readable_partitions=readable_low)
        return va != vb
