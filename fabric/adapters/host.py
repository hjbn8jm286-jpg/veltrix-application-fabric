from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fabric.prisma_live import PrismaLiveStore
from fabric.state import PrismaLikeStore


@dataclass
class HostAdapter:
    """Host-bridge adapter: keeps COMPOSITIO JSON store + optional live Prisma."""

    root: Path
    json_store: PrismaLikeStore | None = None
    live: PrismaLiveStore | None = None

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        if self.json_store is None:
            self.json_store = PrismaLikeStore(self.root / "prisma")

    @property
    def tier(self) -> str:
        return "host-bridge"

    def enable_live_prisma(self, password: str) -> PrismaLiveStore:
        self.live = PrismaLiveStore(self.root / "sovereign", password=password)
        self.live.ensure_container()
        return self.live

    def status(self) -> dict[str, Any]:
        return {
            "tier": self.tier,
            "json_store": str(self.json_store.root) if self.json_store else None,
            "live_prisma": bool(self.live),
            "live_container": str(self.live.container_path) if self.live else None,
        }
