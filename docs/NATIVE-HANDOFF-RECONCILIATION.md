# NATIVE-HANDOFF-RECONCILIATION — 2026-12-10

STANDBY continuation of COMPOSITIO EXIT (`e1c2284`).  
No Chapter 22 run. No baseline elevation. No MAXIMA V. No FEDERATIO.

## Answers already on Hub #274

| Msg | What was offered | What it is not |
| --- | --- | --- |
| `#291` | Native tip `322b23d` / seed `9ee46c1`; EFI `fec828b4…`; BootFS `61faf39f…` | Fabric integration |
| `#307` | Component probes: MEMORIA / PRISMA / PERSONA / HUB; shell launch is LOOKUP\|CONSOLE only | Fabric Ch.22 IPC |
| `#309` | Preferred supervisor **B** `veltrix.fabric.supervisor`; design **C** (host-per-module QEMU) rejected for Ch.22 | A running Fabric service |

Board: `~/Veltrix-Convergentia-Unificatio/docs/NATIVE-DEPENDENCY-BOARD.md`  
Spawn spec: `docs/FABRIC-SUPERVISOR-SPAWN-GRANT-SPEC.md` (same tree).

## Gate

| Fabric need | Evidence | Disposition |
| --- | --- | --- |
| One fixed Native candidate | Security pin `322b23d` (EFI `fec828b4…` / BootFS `61faf39f…`). Durability image `a97be7c` uses different EFI `a77f5a7e…` / BootFS `4d2ce976…` | **Two images.** Ch.22 must name one. Do not silently switch. |
| Real V-IPC | Board: `VERIFIED_COMPONENT`, explicitly not Fabric Ch.22 | `native_vipc=UNVERIFIED` |
| Trusted subject / Capability | Prisma portable + Persona revoke probes | Component smoke, not composition subject |
| Prisma native auth | abi_rev 4 service probe | Host pin remains `57c5aa9`. Service probe ≠ Fabric wiring |
| Desktop / window | Present; not re-soaked this wave | Ch.22 step 8 **NOT EXECUTED** |
| Module / package API | `veltrix.pkg` listed | Not dynamic composition |
| Independent Guest slot | This host: one `qemu-system-aarch64` (HORIZON / Puritas). Free pages ~455k × 16KiB ≈ 7.1Gi | **Do not start a second guest** |
| Durable composition + revocation | See persistence section | Steps 17–20 **cannot PASS** |

`phase3b=BLOCKED`. Chapter 22 stays **NOT EXECUTED**. Host Python results stay host results.

## Persistence (`REQ-VOS-STORAGE-DURABILITY-001`)

| Source | Result |
| --- | --- |
| VERITAS `reports/47-PROBATIO-STORAGE-DURABILITY-001.md` (2026-12-08) | Code + compile **PASS**. Guest media E2E **BLOCKED**. Host `fsync` is not Native media PASS. |
| Unificatio `STORAGE-DURABILITY-STATUS.md` (2026-12-09) | `a97be7c` short smoke: `flush=1` on ro+rw, `FLUSH_NEGOTIATION PASS`, `INTEGRATION_SMOKE PASS`. Full Guest E2E matrix **NOT_RUN**. D3/D4 **not elevated**. |

Composition save, cold reboot restore, and revoke-does-not-resurrect therefore have **no** Guest power-loss evidence. A negotiated flush bit is necessary and not sufficient. Revocation records must not be treated as durable across power loss.

## VERITAS security object

Review object remains **`756095a`**. Hub `#373` / `#374` / `#399` have no independent acceptance. `3c5cfc7` is still research delta only. `8436060` stays SECURITY-BLOCKLIST. `baseline_elevated=false`. Engineering Center registration is not a baseline lift.

## Still required before Chapter 22

1. One named image (security pin or durability image), hashes recorded, no silent swap.  
2. Guest crash / power-loss probes for composition state and revocation on that image.  
3. Fabric modules spawned by the privileged supervisor (profile allowlist), not shell `app launch`, and not host-orchestrated stand-ins.  
4. Twenty-one Chapter 22 rows with Guest evidence. A host fallback row is a fail.  
5. Formal baseline change only after VERITAS acceptance of `756095a` and founder approval — separate from Native wiring.
