# NATIVE-INTEGRATION-MATRIX — NATIVITAS readiness

Freeze: code `8436060` · docs tip `abf717a` · Prisma pin `57c5aa9`.

| Surface | Host 3A | Native evidence (external) | Fabric 3B |
| --- | --- | --- | --- |
| Portable composition core | PASS | n/a | reusable |
| Prisma SOVEREIGN state (host CLI) | WIRED | n/a | not Native |
| Prisma `veltrix.prisma` / svc | n/a | CONVERGENTIA registry: historical native-live | **BLOCKED** pending candidate + env |
| Persona / Capability | host PermissionService + test-not-vid | `veltrix.persona` abi5 historical | **BLOCKED** — reuse only |
| V-IPC (`SYS_IPC_*` 17–19) | n/a | matrix Present on seed | **UNVERIFIED** |
| V-SHM | n/a | SHM family Present; u_shm_* sources | **BLOCKED** |
| v_desktop | LayoutRect host | source PRESENT (Genesis + CONVERGENTIA) | **BLOCKED** |
| V-Package | host manifest install | PARTIAL reports | **BLOCKED** |
| EL0 three-module loop | host in-process | — | **BLOCKED** |
| Application Fabric svc | scaffold name only | not registered | **BLOCKED** |
| Bridge / MedCore | out of scope | BRIDGE_BLOCKED | untouched |

## Separate scoreboard (Chapter 22)

| Gate | Status |
| --- | --- |
| Native EL0 | BLOCKED |
| Native IPC | UNVERIFIED |
| Native GUI | BLOCKED |
| Native Prisma | BLOCKED |
| Native Capability | BLOCKED |
| Native business loop | BLOCKED |

One native component PASS must never promote the whole matrix.
