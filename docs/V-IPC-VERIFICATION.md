# V-IPC-VERIFICATION

| Field | Value |
| --- | --- |
| Status | **UNVERIFIED** (for Application Fabric Phase 3B) |
| Date | 2026-12-08 |

## What was checked (read-only)

| Source | Finding |
| --- | --- |
| Genesis-Day tip string search for `V-IPC` / `vipc` | No named component hit suitable as Fabric contract |
| CONVERGENTIA `ABI-COMPATIBILITY-MATRIX.md` | `SYS_IPC_*` **17–19** listed Present on seed `9ee46c1`; authority **frozen** (VTX-era semantics) |
| CONVERGENTIA `NATIVE-SERVICE-REGISTRY.md` | IPC ops referenced via VTX; not a Fabric-specific verification |
| Fabric live EL0 call of IPC | **NOT EXECUTED** (resource gate BLOCKED) |

## Verdict

- Historical/matrix presence of `SYS_IPC_*` is **not** Fabric Native IPC acceptance.
- Fabric must obtain CONVERGENTIA-confirmed interface version, message layout, timeout/cancel, Capability checks, and SHM release rules on the **same** candidate image used for 3B.
- Until then: Native IPC = **UNVERIFIED**; do not implement speculative IPC wrappers that invent ABI.
