# REAL-COMPOSITION-E2E

**Result:** PASS (host-bridge)  
**Native EL0:** BLOCKED  
**Evidence:** `reports/foundatio-13-step.json`  
**Digest of fixtures/sample.txt:** `d9598bef8592c91b4320c175834fbae2c683221e25c3bc5c27c0aa231d54b335`

## 13 steps

| # | Action | Result |
| --- | --- | --- |
| 1 | Start Text Browse + Integrity Verify modules | PASS |
| 2 | Register real capability handlers | PASS |
| 3 | Split modules from apps | PASS |
| 4 | Resize layouts (480×320 / 400×320) | PASS |
| 5 | Compose workspace with typed edge | PASS |
| 6 | Transfer authorized text via capability + edge | PASS (real bytes) |
| 7 | Integrity module recomputes SHA-256 + analysis_score=2751 | PASS (`simulated=false`) |
| 8 | Save Workspace/Composition/ModuleState *.prisma | PASS |
| 9 | Revoke verify module resource grant | PASS |
| 10 | Subsequent ingest denied | PASS |
| 11 | Detach + independent browse still works | PASS |
| 12 | Cold restore layouts/state | PASS (layout w=480) |
| 13 | Revoked grant remains denied after restore | PASS |

## Adversarial extras

- Malicious Manifest path / request_root → rejected
- Forged signature → rejected
- Cyclic composition → DependencyError
- Handler crash isolates to one module; peer still runs
- Traditional window mode preserved for non-forced split

## Reproduce

```bash
cd ~/Veltrix-Application-Fabric
PYTHONDONTWRITEBYTECODE=1 python3 scripts/run_foundatio.py
```
