# NEXUS-PROBATIO-SPEC

| Field | Value |
| --- | --- |
| Branch | `application-fabric-maxima-probatio` |
| Base MAXIMA harden | `a081fd9` |
| NATIVITAS 3A freeze | `8436060` (**security-blocked for production**) |
| Formal package | `fabric/probatio/` |
| Suite | `tests/test_probatio_nexus.py` |
| `production_clearance` | `false` |
| `phase3b` | `BLOCKED` |

## Mission

Verifiable information-flow security, composition permission propagation, dynamic revocation, and transactional correctness for Application Fabric — without expanding Host product surface or claiming Native PASS.

## Security blocklist

| Freeze | Status |
| --- | --- |
| `8436060` | Contained AF-SEC-01..05 at ship time → **not** a security release candidate |
| `a081fd9` | Dev-side fixes for AF-SEC-01..05; pending VERITAS |
| This branch | PROBATIO research + formal models |

## Scope

Dual-plane authority (C→B) · capability algebra · provenance · revocation · signed snapshots · identity restore · concurrency · SM · noninterference (bounded) · fault injection · Prisma compat (57c5aa9 pin; b7fd29c study-only).
