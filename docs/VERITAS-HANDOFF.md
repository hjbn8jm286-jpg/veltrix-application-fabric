# VERITAS-HANDOFF — NEXUS PROBATIO / MAXIMA II

| Field | Value |
| --- | --- |
| Branch | `application-fabric-maxima-probatio` |
| MAXIMA harden | `a081fd9` |
| NATIVITAS 3A freeze | `8436060` — **security blocklisted for production** |
| Hub (MAXIMA) | memory `f8e7231097164df1` · `#328`/`#329` |
| Hub (native deps) | `#274` retained |
| Dev ≠ VERITAS | **true** |

## Ask of VERITAS

1. Review AF-SEC-01..05 fix adequacy vs dual-plane model.  
2. Do **not** treat `8436060` as security baseline.  
3. Independent acceptance required before any production_clearance change.  
4. Prisma pin remains 57c5aa9; b7fd29c study-only.

## Reproduce

```bash
cd ~/Veltrix-Application-Fabric
git checkout application-fabric-maxima-probatio
python3 -m unittest discover -s tests -p 'test_probatio*.py' -v
python3 -m unittest discover -s tests -p 'test_maxima*.py' -v
python3 scripts/run_nativitas.py
```

Founder approval required to update formal baseline.
