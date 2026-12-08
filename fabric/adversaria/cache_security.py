from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RevocableCache:
    """Caches must not bypass dual-plane authorization after revoke."""

    store: dict[str, Any] = field(default_factory=dict)
    allowed: dict[str, bool] = field(default_factory=dict)

    def put(self, key: str, value: Any, *, authorized: bool) -> None:
        if not authorized:
            raise PermissionError("cache put without auth")
        self.store[key] = value
        self.allowed[key] = True

    def revoke_prefix(self, prefix: str) -> None:
        for k in list(self.store):
            if k.startswith(prefix):
                self.allowed[k] = False

    def get(self, key: str) -> Any:
        if not self.allowed.get(key, False):
            raise PermissionError(f"cache deny after revoke: {key}")
        return self.store[key]
