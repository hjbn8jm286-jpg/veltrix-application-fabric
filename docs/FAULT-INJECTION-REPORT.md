# FAULT-INJECTION-REPORT

| Fault | Result |
| --- | --- |
| Missing MAC on restore | StateError deny |
| Prisma plane None | decide deny `prisma_unconfirmed` |
| Module crash | COMPOSITIO isolation retained |
| Dual-plane Host⊕Prisma disagree | deny |

Disk-full / live Prisma service down: **not injected this round** (resource/soak red lines). Documented as residual.
