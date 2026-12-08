from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable

from .versioned_graph import VersionedComposition


class TxnError(Exception):
    pass


@dataclass
class CompositionTxn:
    graph: VersionedComposition
    _snap_members: list[str] = field(default_factory=list)
    _snap_edges: list[dict[str, Any]] = field(default_factory=list)
    _snap_auth: int = 0
    _open: bool = False
    members: list[str] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)
    auth_generation: int = 0

    def begin(self) -> None:
        if self._open:
            raise TxnError("txn already open")
        cur = self.graph.versions[self.graph.current]
        self._snap_members = list(cur.members)
        self._snap_edges = copy.deepcopy(cur.edges)
        self._snap_auth = cur.auth_generation
        self.members = list(cur.members)
        self.edges = copy.deepcopy(cur.edges)
        self.auth_generation = cur.auth_generation
        self._open = True

    def add_member(self, mid: str) -> None:
        self._require()
        if mid not in self.members:
            self.members.append(mid)

    def remove_member(self, mid: str) -> None:
        self._require()
        self.members = [m for m in self.members if m != mid]
        self.edges = [e for e in self.edges if e["from"] != mid and e["to"] != mid]

    def set_edges(self, edges: list[dict[str, Any]]) -> None:
        self._require()
        self.edges = copy.deepcopy(edges)

    def commit(self, *, validate: Callable[[list[str], list[dict[str, Any]]], None] | None = None) -> int:
        self._require()
        if validate:
            try:
                validate(self.members, self.edges)
            except Exception as exc:
                self.rollback()
                raise TxnError(f"validate failed: {exc}") from exc
        ver = self.graph.commit(
            members=self.members,
            edges=self.edges,
            auth_generation=self.auth_generation,
        )
        self._open = False
        return ver.version

    def rollback(self) -> None:
        if not self._open:
            return
        # Discard working set; graph unchanged
        self.members = list(self._snap_members)
        self.edges = copy.deepcopy(self._snap_edges)
        self.auth_generation = self._snap_auth
        self._open = False

    def _require(self) -> None:
        if not self._open:
            raise TxnError("txn not open")
