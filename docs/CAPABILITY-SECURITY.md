# CAPABILITY-SECURITY

## Rules

- Reuse VOS Capability / V-Permission authority — do not invent a second system.
- Host PermissionService + Prisma live rights both enforce revoke-on-subsequent-use.
- Saved composition state is not a credential.
- Differential vistas via Prisma `project` (server-side omit), not UI hide.
- Identity level this round: `test-not-vid`.

## Adversarial coverage (host 3A)

| Case | Status |
| --- | --- |
| Unauthorized partition read | PASS (PermissionDenied) |
| Revoke then access | PASS |
| Cold restore revoke holds | PASS |
| Derived report guest deny | PASS |
| Missing auth / empty vista | safe deny |
| Malicious Manifest request_root | FOUNDATIO/COMPOSITIO covered |
| Native IPC/SHM attacks | BLOCKED (3B) |
| Prisma container corrupt | PARTIAL (limitations documented) |

No forged Native security PASS.
