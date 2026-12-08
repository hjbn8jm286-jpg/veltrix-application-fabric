# HISTORICAL-REQUIREMENTS

Traceability for Application Fabric. Missing originals are marked **NOT FOUND** — nothing invented.

## Authoritative decisions (2026-12-08)

| Source | Finding |
| --- | --- |
| Notion Application Fabric 立项 `4302cd1b44df815886efd23479e00e74` | Restore as major project; Phase0–1 dual-app split/compose/revoke/cold restore |
| Notion VOS Native `42d2cd1b44df8193a01cc1f69a449923` | Historical index states early VOS intent: apps freely customize/assemble/compose/disassemble/resize; Application Fabric named as early candidate; three projects authorized 2026-12-08 |
| Notion Hub Organismus `42e2cd1b44df81808cd1c86ee19c7c15` | Genome/Evolutio/UEC context; Fabric must reuse, not fork OS |
| SHARED.md Romantica R1/R2 | 13 SDK services + 19-app registry + V-Universe/V-Constellation host-bridge desktop |

## Early VOS design intent

**FOUND (secondary report, not original Nov chat transcript):**

- User intent recorded in VOS Native Notion “历史构想防遗漏索引”: applications can be freely customized, assembled, composed, disassembled, and resized.
- Early assistant candidate name: Application Fabric.
- Related candidates listed: VOS Intent/Intent Process, Agent Runtime, Capability Security, Distributed Execution, Evidence-Based Execution, Self-Evolution Lab, VOS Browser, Hypervisor/Fabric.

**NOT FOUND in this round:**

- Original earliest November full instruction transcript as a single recoverable Hub record specifically titled for Application Fabric object model.
- A standalone pre-2026-12-08 Application Fabric specification document with chaptered APIs.

## Romantica R1 / R2 (FOUND, host-bridge)

Path: `/Users/dangzihao/Documents/ChatGPT/Veltrix-Romantica`

| Item | Status |
| --- | --- |
| 13 SDK services | FOUND: V-ID, V-Memory, V-Vault, V-Drive, V-IPC, V-Event, V-Agent, V-Task, V-Permission, V-Audit, V-Sync, V-Theme, V-Package |
| Platform stubs | FOUND: HostBridgePlatform + VeltrixNativePlatform migration stub |
| 19-app registry | FOUND in `manifests/registry.json` (Logos 9 + Romantica 10 vocabulary; current file lists 19 ids including aurum-iv / v-lens) |
| V-Universe desktop | FOUND report: Shell on `127.0.0.1:8780` with multi-window desktop |
| V-Constellation | FOUND report: real knowledge graph endpoint with measured p95 |
| R1/R2 live apps | Elysium, Alexandria, Eternity, Agora, Serenity |
| Planned registry apps | atlas, chronos, life, realm, mercy, dreamscape, orpheus (and historically others) |

**NOT FOUND as complete original product specs in Hub this round:**

- Full detailed specs for Mercy / Dreamscape / Orpheus beyond registry placeholders
- Definitive “19 application registry full names” document distinct from `registry.json` (registry itself is present)

## Thirteen SDK services — inventory posture for Fabric

Fabric FOUNDATIO does **not** vendor-copy Romantica SDK code. It reuses the **names and responsibilities** and provides host-bridge stand-ins only where needed for Phase 1 acceptance.

| SDK | Fabric Phase 1 |
| --- | --- |
| V-ID | HMAC subject mint/verify stand-in |
| V-Package | Manifest schema + signature |
| V-Permission | Grant/revoke/check with generations |
| V-IPC / V-Event | In-process capability handlers (native IPC BLOCKED) |
| V-Theme | Documented reuse only |
| V-Memory / V-Vault / V-Drive / V-Agent / V-Task / V-Audit / V-Sync | Not reimplemented; compatibility matrix notes deferred |

## Prisma / UNIVERSALIS

Prisma SOVEREIGN exists as a separate project. Fabric persists `Composition.prisma` / `Workspace.prisma` / `ModuleState.prisma` **candidates** as host JSON objects. This is **not** a claim of Native Prisma integration.

## Constraints carried forward

- Do not force all apps to split
- Do not replace functions with screenshots
- Combination requires real dataflow
- Host vs Native evidence must be labeled separately
- production_clearance=false, live_market=0
