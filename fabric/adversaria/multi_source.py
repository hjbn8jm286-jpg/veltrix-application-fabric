from __future__ import annotations

from dataclasses import dataclass, field

from fabric.probatio.algebra import derived_requires_all_sources
from fabric.probatio.provenance import ProvenanceGraph, ProvenanceNode
from fabric.probatio.revocation import RevocationEvent, propagate_revocation


@dataclass
class MultiSourceReport:
    report_id: str
    sources: list[str]
    blocked: set[str] = field(default_factory=set)

    def accessible(self, source_allows: dict[str, bool]) -> bool:
        flags = [bool(source_allows.get(s, False)) for s in self.sources]
        return derived_requires_all_sources(flags)


def build_abc_report_graph() -> tuple[ProvenanceGraph, MultiSourceReport]:
    g = ProvenanceGraph()
    for sid, part in (("A", "private"), ("B", "private"), ("C", "restricted")):
        g.add(
            ProvenanceNode(
                sid,
                "source",
                "owner",
                part,
                1,
                meta={"resource": f"src:{sid}"},
            )
        )
    g.add(
        ProvenanceNode("J", "transform", "join", "private", 1, parents=["A", "B", "C"])
    )
    g.add(
        ProvenanceNode("R", "report", "report", "restricted", 1, parents=["J"])
    )
    return g, MultiSourceReport("R", ["A", "B", "C"])


def revoke_one_source(g: ProvenanceGraph, source: str) -> set[str]:
    prop = propagate_revocation(
        g, RevocationEvent(subject="owner", resource=f"src:{source}", generation=2)
    )
    return prop.blocked_nodes
