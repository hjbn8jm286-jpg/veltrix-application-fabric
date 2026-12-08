# MAXIMA — Authority Model: Three Competing Schemes

Scope: Application Fabric portable core under Native EL0 **BLOCKED**.  
Goal: choose long-term authority architecture for grants, vistas, and cold restore.  
`production_clearance=false` · does not claim Native PASS.

## Problem

Today Fabric has **two live grant planes** after NATIVITAS 3A:

1. Host `PermissionService` (COMPOSITIO hop-by-hop / derived artifacts)
2. Prisma SOVEREIGN Container grants (`fabric-prisma` partitions)

Plus historical `AuthorizationRef` JSON that must never become a credential.  
Risk: dual authority, snapshot resurrection, derived-grant bypass of source revoke.

---

## Scheme A — Host-Primary, Prisma-as-Storage

| Axis | Assessment |
| --- | --- |
| Architecture | PermissionService is sole runtime oracle; Prisma stores opaque sealed blobs |
| Security | Weak unless snapshots are integrity-protected; host JSON tampering resurrects grants |
| Performance | Fast in-process checks |
| Extensibility | Poor for multi-subject vistas already solved by Prisma `project` |
| Maintenance | Simple now; diverges from VOS Capability later |

**Verdict:** Acceptable only as transitional host-bridge; not the end state.

---

## Scheme B — Prisma-Primary, Host Mirror Cache

| Axis | Assessment |
| --- | --- |
| Architecture | Container grant/revoke/project is authoritative; host cache must be disposable |
| Security | Aligns with SPECTRUM vistas; cold open re-reads live grants; `.auth` co-rollback required |
| Performance | CLI round-trips today; Native `svc_prisma` later |
| Extensibility | Natural multi-subject / partition isolation |
| Maintenance | Requires adapter discipline; forbid AuthorizationRef bypass |

**Verdict:** **Preferred target** for NATIVITAS→Native. Host PermissionService becomes a cache + hop scheduler, not a second root of trust.

---

## Scheme C — Explicit Dual-Plane with Lattice Join

| Axis | Assessment |
| --- | --- |
| Architecture | Action allowed iff `HostGrant ∧ PrismaGrant` (and later ∧ Capability) |
| Security | Strongest least-privilege; fails closed if either plane denies |
| Performance | Double checks; must avoid TOCTOU with generation watermarks |
| Extensibility | Clean insertion of Native Capability as third plane |
| Maintenance | Highest complexity; needs formal invariants + property tests |

**Verdict:** **Near-term hardening path** while Native Capability is UNVERIFIED — implement join for derived/report paths now; migrate toward B when Prisma native service is pinned.

---

## Selection (this MAXIMA round)

1. Adopt **Scheme C join** for derived artifact access and signed host permission envelopes (fix defects now).  
2. Keep PrismaLiveStore as co-authority for sovereign objects (3A).  
3. Document migration to **Scheme B** when CONVERGENTIA delivers Prisma native + Capability.  
4. Reject Scheme A as long-term.

Comparable baseline: same COMPOSITIO 20-step + NATIVITAS 3A suites; no Native env required.
