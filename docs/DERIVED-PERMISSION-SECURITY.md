# DERIVED-PERMISSION-SECURITY (AF-SEC-01)

## Chain under test

`Source A → Module B → Report C → Index D → Summary E`

Revoke A ⇒ propagate blocks B..E; cancels pending ops; invalidates caches.

## Old vs new

| Version | Rule | Evidence |
| --- | --- | --- |
| Pre-`a081fd9` | `ok_source ∨ ok_art` | `_legacy_derived_or_logic(False,True)==True` |
| `a081fd9`+ | source mandatory | `test_af_sec_01_old_vs_new` |

Multi-source default: **all** necessary sources. Downgrade disclosures need explicit separate rules (not implemented as silent weaken).
