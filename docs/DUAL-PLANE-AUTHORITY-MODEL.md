# DUAL-PLANE-AUTHORITY-MODEL

Scheme **C** (current): allow iff authenticated ∧ ¬revoked ∧ ¬expired ∧ scope ∧ capability ∧ dataflow ∧ **Host** ∧ **Prisma** (confirmed).

Scheme **B** (target): Prisma information authority + VOS Capability execution constraint; Host becomes cache.

**Forbidden:** `Host ∨ Prisma` enlargement · Prisma as OS-permission bypass · treating AuthorizationRef as live credential.

Implementation: `fabric/probatio/authority.py::decide` · exhaustive check `check_dual_plane_conjunction` (256× prisma-tri-state lattice explored in tests).
