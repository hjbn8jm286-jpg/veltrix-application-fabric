# PERFORMANCE-REPORT

## COMPOSITIO baseline (frozen)

Create/destroy loops: {"loops": 30, "total_ms": 2.322, "avg_ms": 0.077, "runtime_tier": "host-bridge", "note": "Create/destroy without full process reset; leak check is qualitative."}

## NATIVITAS 3A

Host Prisma CLI round-trips measured inside `test_nativitas_3a` wall time (~2–3s for 6 tests including grant/revoke/cold). Suite timing after `scripts/run_nativitas.py` lands in `reports/nativitas-summary.json`.

## Phase 3B Native metrics

Status: **BLOCKED** — not measured (module start, IPC latency, layout response, cold restore, memory/CPU trends).

Baselines only; not VOS hardware gates. Do not reset systems to mask leaks.
