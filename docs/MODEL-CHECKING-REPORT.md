# MODEL-CHECKING-REPORT

## Retained (PROBATIO/ADVERSARIA)

Dual-plane lattice · composition SM · topologies · closure · capability bind

## UNIVERSALIS

| Model | Method | Result |
| --- | --- | --- |
| DynamicCompositionSM path | Executable transitions | PASS |
| Version monotonicity | commit/restore_as_current | PASS |
| Txn atomicity | validate-fail rollback | PASS |
| Negotiate differential | host×prisma cases | PASS |

Assumptions: abstract phases; no Native IPC; no timing. Model ≠ full-system proof.
