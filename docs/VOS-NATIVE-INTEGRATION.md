# VOS-NATIVE-INTEGRATION

## Current status

| Item | Status |
| --- | --- |
| Host FOUNDATIO / COMPOSITIO | PASS (regression protected) |
| Prisma live host (3A) | WIRED via `fabric-prisma` |
| Portable core / adapters | ESTABLISHED |
| v_desktop / V-SHM / EL0 module runtime | NOT integrated this round |
| QEMU EL0 21-step Native acceptance | **BLOCKED** |
| Reason | Free disk ~12Gi; active Puritas/AURUM QEMU; V-Mail EPISTULA soak; spec forbids interference |

## Planned Native mapping (not executed)

1. Module handlers → EL0 services via verified V-IPC
2. Layout → v_desktop / V-SHM
3. Grants → kernel Capability / V-Permission
4. State → Native Prisma service (ABI 4 on CONVERGENTIA)
5. Package → V-Package without unrelated image rebuilds

## Honesty rule

Any host log is `runtime_tier=host-bridge`. Native claims require separate QEMU evidence with commit/hash. Host Python SHA-256 must never be labeled Native PASS.
