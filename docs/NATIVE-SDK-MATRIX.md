# NATIVE-SDK-MATRIX

Cross-walk of Romantica 13 SDK exports vs Application Fabric Phase 3 readiness.

| SDK area | Host COMPOSITIO | NATIVITAS 3A | Native 3B |
| --- | --- | --- | --- |
| Module manifest | PASS | PASS | BLOCKED |
| Capability declare | PASS | PASS | BLOCKED |
| Permission grant/revoke | host PermissionService | + Prisma live rights | V-Permission reuse TBD |
| State persist | PrismaLikeStore JSON | PrismaLiveStore SOVEREIGN | Native Prisma svc BLOCKED |
| IPC | in-process handlers | n/a | V-IPC UNVERIFIED on Genesis tip |
| Desktop layout | LayoutRect host | portable layout object | v_desktop source PRESENT; not wired |
| Package | host install | prepare | V-Package PARTIAL evidence |
| UECS / UEC | vocabulary | coordinate only | no conflicting standards |

See also `docs/SDK-13-INTERFACE-INVENTORY.md`. AURUM VITA stays out of general composition/data sharing.
