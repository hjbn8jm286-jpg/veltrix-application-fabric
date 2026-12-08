# COUNTEREXAMPLE-LEDGER

| ID | Found | Status |
| --- | --- | --- |
| AF-SEC-01 | derived OR-bypass | Fixed `a081fd9`; reproduced as legacy in PROBATIO |
| AF-SEC-02 | unsigned snapshot | Fixed; tamper MAC fails |
| AF-SEC-03 | subject spoof restore | Fixed |
| AF-SEC-04 | unlocked concurrency | Fixed RLock |
| AF-SEC-05 | old snap clears revoke | Fixed tombstones |
| PROBATIO-barrier | Barrier(8) vs 9 threads hang | Fixed in test (not product) |

No open model-check counterexamples in current bounded runs.
