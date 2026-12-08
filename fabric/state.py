from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .errors import StateError


class PrismaLikeStore:
    """Host-bridge versioned JSON objects named *.prisma.

    This is NOT Veltrix Prisma SOVEREIGN / Native EL0. It only models the
    Composition.prisma / Workspace.prisma / ModuleState.prisma candidates
    for Phase 1 host acceptance. Keys must never be persisted.
    """

    FORBIDDEN_KEY_FRAGMENTS = ("secret", "private_key", "api_key", "password", "token")

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, name: str) -> Path:
        if "/" in name or "\\" in name or ".." in name:
            raise StateError(f"illegal prisma object name: {name}")
        if not name.endswith(".prisma"):
            name = f"{name}.prisma"
        return self.root / name

    def _scrub(self, obj: Any, path: str = "") -> Any:
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                lk = str(k).lower()
                if any(f in lk for f in self.FORBIDDEN_KEY_FRAGMENTS):
                    raise StateError(f"refused to persist secret-like field: {path}.{k}")
                out[k] = self._scrub(v, f"{path}.{k}")
            return out
        if isinstance(obj, list):
            return [self._scrub(x, f"{path}[]") for x in obj]
        return obj

    def save(self, name: str, payload: dict[str, Any]) -> Path:
        clean = self._scrub(payload)
        path = self.path_for(name)
        data = json.dumps(clean, ensure_ascii=False, indent=2, sort_keys=True)
        fd, tmp = tempfile.mkstemp(prefix=".prisma-", dir=str(self.root))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return path

    def load(self, name: str) -> dict[str, Any]:
        path = self.path_for(name)
        if not path.exists():
            raise StateError(f"missing prisma object: {name}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise StateError(f"corrupt prisma object {name}: {exc}") from exc
        if not isinstance(data, dict):
            raise StateError(f"prisma object must be object: {name}")
        return data
