# PERFORMANCE-REPORT

**Runtime tier:** host-bridge  
**Hardware gate:** not set (measure-first rule)

## Smoke baseline (`reports/performance-smoke.json`)

| Metric | Value |
| --- | --- |
| browse invokes | 50 |
| total_ms | 1.967 |
| avg_ms | 0.039 |

## E2E internal metrics

See `reports/foundatio-13-step.json` → `metrics` (module_install / compose / invoke / layout_update). Values are host microbenchmarks only.

## Explicit non-claims

- Not VOS EL0 IPC latency
- Not desktop frame timing
- Not a production SLO
