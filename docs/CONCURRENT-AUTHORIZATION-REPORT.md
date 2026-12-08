# CONCURRENT-AUTHORIZATION-REPORT (AF-SEC-04)

`PermissionService` uses `threading.RLock` around grant/revoke/check/snapshot/restore.

Tests: 8 readers + 1 revoker barrier; MAXIMA 16-thread storm.

**Linearization:** check result is instantaneous; must not be treated as a permanent future permit (TOCTOU residual for long execute — callers must re-check at side-effect points).
