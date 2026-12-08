# VERITAS-HANDOFF — Application Fabric NATIVITAS 3A

| Field | Value |
| --- | --- |
| Path | `~/Veltrix-Application-Fabric` |
| Branch | `application-fabric-nativitas` |
| Freeze commit | `843606080bc446226f8ea3d2ab6da4f7dfcf2fce` |
| Base COMPOSITIO | `c328daa` |
| Base FOUNDATIO | `ce33395` |
| Prisma pin | `57c5aa9` (`57c5aa979d755a3119dc63cbc8a5bdafae018a78`) |
| Runtime | host-bridge + real PrismaLiveStore |
| Native EL0 / GUI / business loop | **BLOCKED** |
| `production_clearance` | `false` |
| `live_market` | `0` |
| NATIVITAS complete | **false** (3B gated) |

## Reproduce

```bash
cd ~/Veltrix-Application-Fabric
bash scripts/pin_prisma_sovereign.sh
cd tools/fabric-prisma && CARGO_TARGET_DIR=/Users/dangzihao/Veltrix-Prisma/target cargo build --release --offline
cd ../..
PYTHONDONTWRITEBYTECODE=1 python3 scripts/run_nativitas.py
# also protect prior suites:
python3 scripts/run_foundatio.py
python3 scripts/run_compositio.py
```

## Honesty

Do not upgrade host PASS to Native PASS. Phase 4 FEDERATIO not started.
