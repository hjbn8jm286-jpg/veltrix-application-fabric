# VOS-NATIVE-INTEGRATION

## Current status

| Item | Status |
| --- | --- |
| Host FOUNDATIO runtime | Implemented |
| v_desktop / V-SHM / EL0 module runtime | NOT integrated this round |
| QEMU EL0 repeat of 13-step flow | **BLOCKED** |
| Reason | Free disk ~12Gi; active Puritas/AURUM QEMU processes; V-Mail EPISTULA soak (`vigilia_soak_4h.py`) running; spec forbids interfering with soak/ports/disks |

## Planned Native mapping (not executed)

1. Module handlers → EL0 services via V-IPC
2. Layout → v_desktop windows / V-SHM surfaces
3. Grants → kernel Capability objects
4. Prisma candidates → real Prisma partitions when UNIVERSALIS pins allow
5. Package install → V-Package on bootfs without rebuilding unrelated images

## Honesty rule

Any screenshot or host log must be labeled `runtime_tier=host-bridge`. Native claims require separate QEMU evidence with commit/hash.
