from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class StateBlob:
    schema: str
    schema_version: str
    config: dict[str, Any]
    cache: dict[str, Any]
    provenance_refs: list[str]
    auth_generation_at_save: int


def migrate_state(
    blob: StateBlob,
    *,
    target_schema: str,
    target_version: str,
    current_auth_generation: int,
    allow_schemas: set[str],
) -> StateBlob:
    if blob.schema not in allow_schemas or target_schema not in allow_schemas:
        raise ValueError("incompatible schema")
    if blob.auth_generation_at_save > current_auth_generation:
        raise ValueError("future auth generation in blob")
    # Must not revive revoked rights — strip auth-bearing cache keys
    clean_cache = {
        k: v
        for k, v in blob.cache.items()
        if not str(k).startswith("auth:") and not str(k).startswith("grant:")
    }
    return StateBlob(
        schema=target_schema,
        schema_version=target_version,
        config=dict(blob.config),
        cache=clean_cache,
        provenance_refs=list(blob.provenance_refs),
        auth_generation_at_save=current_auth_generation,  # rebase to live
    )
