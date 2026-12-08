# CAPABILITY-INTERFACE

UECS-shaped capability records:

```json
{
  "name": "ingest",
  "input_type": "VerifyRequest",
  "output_type": "VerifyResult",
  "permissions": ["read", "execute", "dataflow"],
  "timeout_ms": 2000,
  "side_effects": ["update_module_state"]
}
```

## Invocation rules

1. Module must be RUNNING (not PAUSED/CRASHED).
2. Capability name must be declared in manifest.
3. Runtime checks subject grant on the resource before handler execution.
4. Dataflow edges call destination capability with real payloads — no preset success tables.
5. Handler exceptions mark that module CRASHED; other modules keep running.

## FOUNDATIO demo capabilities

| Module | Capability | Real behavior |
| --- | --- | --- |
| mod.text.browse | browse | Reads fixture bytes, returns text + SHA-256 |
| mod.text.browse | emit | Emits authorized digest/text for edges |
| mod.integrity.verify | ingest | Recomputes SHA-256 + deterministic analysis score |
