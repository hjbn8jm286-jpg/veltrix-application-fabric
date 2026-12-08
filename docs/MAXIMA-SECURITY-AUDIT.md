# MAXIMA — Deep Security Audit (Application Fabric portable core)

Date: 2026-12-08  
Scope: host-bridge + PrismaLiveStore 3A · **not** VERITAS independent acceptance · **not** Native EL0  
Auditor stance: attacker who can edit host Workspace.prisma / race grants / abuse derived artifacts.

## Findings

| ID | Severity | Issue | Status |
| --- | --- | --- | --- |
| AF-SEC-01 | **High** | `check_derived_access` allowed access when `derived:*` grant existed even after **source** revoke (`ok_source or ok_art`) | **Fixed** — source grant mandatory (Scheme C) |
| AF-SEC-02 | **High** | Unsigned permission snapshots: forged JSON could set `revoked=false` | **Fixed** — HMAC on snapshot; restore requires MAC |
| AF-SEC-03 | **High** | Cold restore trusted `subject_id` from snapshot (identity spoof) | **Fixed** — remint + reject mismatch |
| AF-SEC-04 | **Medium** | Concurrent grant/revoke/check without lock (TOCTOU / torn state) | **Fixed** — `threading.RLock` |
| AF-SEC-05 | **Medium** | In-memory revoke lost if older signed snapshot restored mid-session | **Fixed** — revocation tombstones merge |
| AF-SEC-06 | **Low** | Dual authority Host vs Prisma still incomplete join for all invoke paths | **Open** — migrate toward Scheme B/C; tracked in `MAXIMA-AUTHORITY-SCHEMES.md` |
| AF-SEC-07 | Info | Identity remains `test-not-vid` | Documented; Native V-ID blocked |

## Attack paths exercised

1. Source revoke + keep `derived:*` → must DENY  
2. Tamper grant kinds after MAC → restore StateError  
3. Revoke then restore older MAC'd snapshot in same process → still DENY  
4. Spoof module subject_id in workspace file → FabricError  
5. 16-thread grant/revoke/check storm → invariants hold  

## Explicit non-claims

- Does not replace VERITAS  
- Does not clear Phase 3B / Native IPC / GUI  
- `production_clearance=false` · `live_market=0` · `nativitas_complete=false`

## Residual risk

Host MAC uses Fabric identity secret (HMAC). Compromise of that secret forges snapshots — acceptable only until Prisma-primary (Scheme B) or Native Capability plane lands.
