# NATIVE-DEPENDENCY-REQUEST — Application Fabric → CONVERGENTIA

| Field | Value |
| --- | --- |
| From | Application Fabric / NATIVITAS |
| To | VOS CONVERGENTIA integration owner |
| Date | 2026-12-08 |
| Fabric freeze (code) | `843606080bc446226f8ea3d2ab6da4f7dfcf2fce` |
| Fabric tip (docs stamp) | `abf717adddeb850bd67450e22e3e221f9c57f24b` |
| Hub (3A) | memory `736a01b99e00239a` · handoff `#268` · note `#269` |
| Hub (this request) | question `#274` · memory `a97117e8d2ba3113` |
| Priority | Native wiring coordination — **not** host feature expansion |
| `production_clearance` | `false` |
| `live_market` | `0` |
| `nativitas_complete` | `false` |

## Context

Phase 3A host-side Prisma SOVEREIGN wiring is accepted PASS. Phase 3B Native EL0/GUI/business loop remains **BLOCKED** pending a coordinated native candidate and spare test environment. Fabric will not invent ABI, clone duplicate Native trees, disturb soak/QEMU, or claim Native PASS from host Python.

## Requests (blocking for Phase 3B)

1. **Usable VOS native candidate** — single pinned image/worktree authorized for Application Fabric EL0 tests (prefer CONVERGENTIA tip with MEMORIA 74/75; do not use tips where ANON_MAP absent).
2. **V-IPC interface & version** — authoritative docs + headers for `SYS_IPC_*` (17–19) as Fabric modules will use them; current Fabric status: **UNVERIFIED** (must not infer from Genesis history alone).
3. **Capability & permission interfaces** — grant/revoke/check surfaces Fabric must call (reuse Persona/`veltrix.persona` and VOS Capability; no second authority).
4. **Prisma native service API** — `veltrix.prisma` / `svc_prisma` wire + abi_rev to use for composition state (CONVERGENTIA registry shows native-live evidence historically; Fabric needs pin for *this* candidate).
5. **EL0 runtime rules** — process model, resource limits, fault isolation expectations for three user modules + one composition service.
6. **v_desktop + V-SHM** — window create/layout/split/float APIs and SHM surface contract for composable modules.
7. **V-Package** — install/sign/upgrade/rollback surface for Fabric modules.
8. **ABI allocation & compatibility** — reserved service name for `veltrix.application_fabric` (provisional); confirm no collision with AURUM ops 28/29 or frozen IPC 17–19; do **not** authorize Fabric to mint global sysops unilaterally.
9. **Reusable build artifacts** — EFI/bootfs/candidate hashes already pinned under CONVERGENTIA `pins/` if safe to reuse without rebuild.
10. **Independent native test environment** — disk headroom + QEMU slot **not** shared with Puritas/AURUM soak or V-Mail `vigilia_soak`.

## Honesty constraints

- V-IPC remains **UNVERIFIED** until CONVERGENTIA confirms on the candidate Fabric will run.
- Source file presence (`v_desktop.rs`, `svc_prisma.rs`) ≠ acceptance.
- Bridge remains out of scope (`BRIDGE_BLOCKED`); MedCore untouched.
- AURUM VITA excluded from general composition/data sharing.

## Acceptance when deps arrive

Fabric will execute NATIVITAS Chapter 22 (21 native steps) and score separately: Native EL0 / IPC / GUI / Prisma / Capability / business loop. Until then: **integration standby**.
