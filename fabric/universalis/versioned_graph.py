from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CompositionVersion:
    version: int
    members: list[str]
    edges: list[dict[str, Any]]
    auth_generation: int
    parent_version: int | None = None


@dataclass
class VersionedComposition:
    composition_id: str
    current: int = 0
    versions: dict[int, CompositionVersion] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.versions:
            self.versions[0] = CompositionVersion(0, [], [], 0, None)

    def commit(
        self,
        *,
        members: list[str],
        edges: list[dict[str, Any]],
        auth_generation: int,
    ) -> CompositionVersion:
        parent = self.current
        nxt = parent + 1
        # Forbid old version overwriting current
        if nxt <= self.current:
            raise ValueError("version must advance")
        ver = CompositionVersion(
            version=nxt,
            members=list(members),
            edges=copy.deepcopy(edges),
            auth_generation=auth_generation,
            parent_version=parent,
        )
        self.versions[nxt] = ver
        self.current = nxt
        return ver

    def checkout(self, version: int) -> CompositionVersion:
        if version not in self.versions:
            raise KeyError(version)
        # Reading historical OK; applying as current requires explicit migrate
        return self.versions[version]

    def restore_as_current(self, version: int, *, auth_generation: int) -> CompositionVersion:
        """Restore topology snapshot as NEW version — does not revive old auth gen."""
        old = self.checkout(version)
        return self.commit(
            members=old.members,
            edges=old.edges,
            auth_generation=auth_generation,  # must be current live auth
        )
