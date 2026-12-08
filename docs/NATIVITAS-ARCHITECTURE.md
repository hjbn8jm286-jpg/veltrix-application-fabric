# NATIVITAS Architecture — Application Fabric Phase 3

| Field | Value |
| --- | --- |
| Branch | `application-fabric-nativitas` |
| Base COMPOSITIO | `c328daa` (0.2.0 freeze candidate) |
| Base FOUNDATIO | `ce33395` |
| Phase | 3A first; 3B gated |
| `production_clearance` | `false` |
| `live_market` | `0` |

## Mission

Move Application Fabric from host-bridge technical candidate toward VOS-native application composition infrastructure — without pretending host prototypes are Native PASS.

## Layering

1. **Portable core** (`fabric/portable`) — composition, manifests, permission *API*, types.
2. **Host adapter** (`fabric/adapters/host`) — PrismaLikeStore JSON + PrismaLiveStore SOVEREIGN CLI.
3. **Native adapter** (`fabric/adapters/native`) — scaffold only; status from resource gate.
4. **Native desktop / IPC** — Phase 3B; currently BLOCKED.

## Prisma

- Pin: SOVEREIGN `57c5aa979d755a3119dc63cbc8a5bdafae018a78`
- Bridge: `tools/fabric-prisma` (path-dep; freeze sources unmodified)
- Identity: `test-not-vid` until Native V-ID ready

## Honesty

- Phase 3A: real Container create/put/get/grant/revoke/project on host.
- Phase 3B: EL0 + v_desktop + real IPC — **BLOCKED** while disk &lt; 40Gi or QEMU/V-Mail soak active.
- Do not run SHA-256 on host Python and label the result Native PASS.
