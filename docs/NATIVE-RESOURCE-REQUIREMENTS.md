# NATIVE-RESOURCE-REQUIREMENTS

Inventory timestamp: **2026-12-08T20:20+08:00** (bounded, read-only; single pass).

## Live host resources

| Metric | Observed |
| --- | --- |
| Volume | `/Users/dangzihao` total ≈ 926.3 GiB |
| Free | **11.41 GiB** |
| Used | **98.8%** |
| Gate threshold (Fabric 3B) | ≥ 40 GiB free preferred |
| Verdict | **INSUFFICIENT** |

## Active workloads (do not terminate)

| Kind | Count | Notes |
| --- | --- | --- |
| `qemu-system-aarch64` | **4** | Puritas / aurum-unitas pin-align + rel-debug |
| V-Mail soak | **2** | `vigilia_soak_4h.py` + agent watch |
| UTM / other QEMU launcher | 1 | Ubuntu Desktop guest (unrelated) |

## Estimated Native campaign needs (order-of-magnitude)

| Need | Estimate | Rationale |
| --- | --- | --- |
| Incremental native rebuild | 2–8 GiB | Avoid if reusable bootfs/candidate available |
| ESP + data images for dedicated Fabric QEMU | 0.5–2 GiB | New slot; must not share soak disks |
| Logs / reports | &lt; 0.2 GiB | |
| **Recommended free before 3B** | **≥ 40 GiB** | Matches prior NATIVITAS gate; protects soak trees |

## Reusable artifacts (read-only; no clone)

| Artifact | Path | Note |
| --- | --- | --- |
| CONVERGENTIA Native source | `/Users/dangzihao/Veltrix-CONVERGENTIA/Veltrix-Native` (~12M) | Prefer over new clone |
| CONVERGENTIA pins | `pins/SOURCES.json`, `pins/SHA256SUMS` | EFI/bootfs hashes recorded |
| CONVERGENTIA candidate | `candidate/` (~12M) | Intake only; not Fabric-accepted |
| Host `fabric-prisma` | `/Users/dangzihao/Veltrix-Prisma/target/release/fabric-prisma` | Phase 3A only — **not** Native PASS |
| `bootfs.img` (Puritas) | `.../aurum-unitas/target/disks/bootfs.img` (~20M) | **In use by soak/QEMU — do not reclaim** |
| Genesis Native target | ~788M under Genesis-Day | Do not disturb; not Fabric candidate |

## Policy this round

- No process kills.
- No V-Mail soak interference.
- No duplicate large Native clones.
- No deletion of Cursor DBs / foreign worktrees.
- **Stop further resource probing** until integration owner provides a cleared environment.

## Gate

`phase3b_native_el0 = BLOCKED`  
Reasons: `disk_pressure_<40Gi`, `active_qemu`, `active_vmail_soak`.
