# ARCHITECTURE-BENCHMARK

| Metric | A Host-primary | B Prisma-primary | C Dual join |
| --- | --- | --- | --- |
| Auth decision cost | lowest (in-proc) | CLI/native IPC | both planes |
| Revoke propagation | host-local | container gen | join + provenance |
| Concurrent safety | needs lock | container serializes | lock + prisma |
| Provenance cost | optional | natural partitions | graph + planes |
| Isolation | weak without MAC | SPECTRUM vistas | strongest near-term |
| Portability | high | needs Native | transitional |
| Long-term risk | dual divergence | capability sync | complexity |

B Native measurements: **BLOCKED / model-only** until env clears.
