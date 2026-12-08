from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TopologyKind(str, Enum):
    LINEAR = "linear"
    STAR = "star"
    TREE = "tree"
    MULTI_SOURCE = "multi_source"
    SHARED_MODULE = "shared_module"
    NESTED = "nested"
    DYNAMIC_RECONNECT = "dynamic_reconnect"


@dataclass
class CompositionSpec:
    composition_id: str
    members: list[str]
    edges: list[dict[str, Any]]
    kind: TopologyKind
    nested_of: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


def build_topology(kind: TopologyKind, *, prefix: str = "adv") -> CompositionSpec:
    """Build abstract composition topologies for adversarial research."""
    if kind == TopologyKind.LINEAR:
        members = [f"{prefix}.m1", f"{prefix}.m2", f"{prefix}.m3"]
        edges = [
            {"from": members[0], "to": members[1], "capability": "ingest"},
            {"from": members[1], "to": members[2], "capability": "build"},
        ]
        return CompositionSpec(f"{prefix}.linear", members, edges, kind)

    if kind == TopologyKind.STAR:
        hub = f"{prefix}.hub"
        leaves = [f"{prefix}.l{i}" for i in range(3)]
        edges = [{"from": leaf, "to": hub, "capability": "ingest"} for leaf in leaves]
        return CompositionSpec(f"{prefix}.star", [hub, *leaves], edges, kind)

    if kind == TopologyKind.TREE:
        root, a, b, c, d = (
            f"{prefix}.root",
            f"{prefix}.a",
            f"{prefix}.b",
            f"{prefix}.c",
            f"{prefix}.d",
        )
        edges = [
            {"from": a, "to": root, "capability": "ingest"},
            {"from": b, "to": root, "capability": "ingest"},
            {"from": c, "to": a, "capability": "emit"},
            {"from": d, "to": b, "capability": "emit"},
        ]
        return CompositionSpec(f"{prefix}.tree", [root, a, b, c, d], edges, kind)

    if kind == TopologyKind.MULTI_SOURCE:
        sources = [f"{prefix}.srcA", f"{prefix}.srcB", f"{prefix}.srcC"]
        join = f"{prefix}.join"
        report = f"{prefix}.report"
        edges = [
            {"from": s, "to": join, "capability": "ingest"} for s in sources
        ] + [{"from": join, "to": report, "capability": "build"}]
        return CompositionSpec(
            f"{prefix}.multisrc",
            [*sources, join, report],
            edges,
            kind,
            meta={"sources": list(sources)},
        )

    if kind == TopologyKind.SHARED_MODULE:
        shared = f"{prefix}.shared"
        return CompositionSpec(
            f"{prefix}.shared_placeholder",
            [shared, f"{prefix}.a1", f"{prefix}.b1"],
            [
                {"from": f"{prefix}.a1", "to": shared, "capability": "ingest"},
                {"from": f"{prefix}.b1", "to": shared, "capability": "ingest"},
            ],
            kind,
            meta={"shared": shared, "compositions": [f"{prefix}.compA", f"{prefix}.compB"]},
        )

    if kind == TopologyKind.NESTED:
        parent = f"{prefix}.parent"
        child = f"{prefix}.child"
        return CompositionSpec(
            parent,
            [f"{prefix}.m1", child],
            [{"from": f"{prefix}.m1", "to": child, "capability": "ingest"}],
            kind,
            nested_of=None,
            meta={"child": child, "max_depth": 8},
        )

    # DYNAMIC_RECONNECT
    members = [f"{prefix}.m1", f"{prefix}.m2", f"{prefix}.m3"]
    edges = [{"from": members[0], "to": members[1], "capability": "ingest"}]
    return CompositionSpec(
        f"{prefix}.dyn",
        members,
        edges,
        kind,
        meta={"reconnect_edges": [
            {"from": members[1], "to": members[2], "capability": "build"},
            {"from": members[0], "to": members[2], "capability": "build"},
        ]},
    )


def detect_cycle(members: list[str], edges: list[dict[str, Any]]) -> bool:
    graph = {m: [] for m in members}
    for e in edges:
        if e["from"] in graph and e["to"] in graph:
            graph[e["from"]].append(e["to"])
    visiting: set[str] = set()
    done: set[str] = set()

    def dfs(n: str) -> bool:
        if n in done:
            return False
        if n in visiting:
            return True
        visiting.add(n)
        for nxt in graph[n]:
            if dfs(nxt):
                return True
        visiting.discard(n)
        done.add(n)
        return False

    return any(dfs(n) for n in members)
