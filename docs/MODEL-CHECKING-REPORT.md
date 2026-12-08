# MODEL-CHECKING-REPORT

## PROBATIO (retained)

| Model | Method | Result |
| --- | --- | --- |
| Dual-plane decide | Exhaustive lattice | PASS |
| Composition SM | Bounded BFS | PASS |

## ADVERSARIA additions

| Model | Method | Result |
| --- | --- | --- |
| Topology cycle | Graph DFS | PASS (`detect_cycle`) |
| Closure no-expansion | Executable invariant | PASS |
| Capability bind | HMAC + field equality | PASS |
| Async delivery | Generation×grant×alive | PASS |
| Shared-module isolation | Dual composition broker | PASS |

Assumptions: abstract topologies; no Native IPC; no timing channels.
Model PASS ≠ full-system proof.
