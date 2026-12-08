# SECURITY-MODEL

## Principles

1. Declaration ≠ authorization
2. Composition does not inherit all member permissions
3. Revoke must deny subsequent access (not UI hiding)
4. Layout ≠ privilege
5. Crash isolation between modules
6. Cold restore re-validates current grants
7. No plaintext secrets in state snapshots

## Threats covered in FOUNDATIO tests

| Threat | Result |
| --- | --- |
| Malicious Manifest (`../`, request_root) | Rejected |
| Forged signature | Rejected |
| Over-privilege via composition auto-grant | Not implemented; grants explicit only |
| Cyclic composition | DependencyError |
| Module crash | Module CRASHED; peer continues |
| Revoked grant replay after cold restore | Denied |
| Path traversal in browse | Denied |

## Out of scope this round

- Full RSFA/Bridge cross-domain (BLOCKED)
- Hardware attestation
- Paid model AI modules
- Production clearance
