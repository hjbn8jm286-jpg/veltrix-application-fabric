# PERFORMANCE-REPORT — ADVERSARIA

Bounded microbench (unittest wall, order-of-ms):

| Op | Observation |
| --- | --- |
| Topology build ×7 | sub-ms |
| Capability bind+verify | sub-ms |
| Shared broker dual invoke | sub-ms |
| Concurrent harness 5 threads | &lt;2s barrier timeout budget |
| Model lattice (PROBATIO) | &lt;100ms |

Native/scale growth curves: **BLOCKED** (no 3B env). Resource limits enforced in closure allocate.
