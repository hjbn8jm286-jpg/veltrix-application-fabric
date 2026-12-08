# VERITAS-HANDOFF — Application Fabric COMPOSITIO 0.2.0

| Field | Value |
| --- | --- |
| Path | ~/Veltrix-Application-Fabric |
| Branch | application-fabric-compositio |
| Base FOUNDATIO | ce33395 |
| Runtime | host-bridge |
| Native EL0 | BLOCKED |
| production_clearance | false |
| live_market | 0 |

Reproduce:
```bash
cd ~/Veltrix-Application-Fabric
PYTHONDONTWRITEBYTECODE=1 python3 scripts/run_compositio.py
shasum -a 256 -c SHA256SUMS
```

Do not upgrade host PASS to Native PASS.
