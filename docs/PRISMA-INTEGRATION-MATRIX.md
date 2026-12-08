# PRISMA-INTEGRATION-MATRIX

```json
{
  "host_json_candidates": "PASS",
  "prisma_sovereign": "PARTIAL/NOT_WIRED",
  "native_el0": "BLOCKED",
  "probe": {
    "status": {
      "host_json_candidates": "PASS",
      "prisma_sovereign_import": "PARTIAL",
      "native_el0": "BLOCKED",
      "notes": [
        "Fabric persists Composition/Workspace/ModuleState as host *.prisma JSON.",
        "No prisma-core source is copied into this repository.",
        "SOVEREIGN create/grant/revoke/restore not invoked in COMPOSITIO 0.2.0 host suite.",
        "Native Prisma EL0 remains BLOCKED (disk + active soak/QEMU)."
      ]
    },
    "trees": [
      {
        "path": "/Users/dangzihao/Veltrix-Prisma/prisma-core",
        "exists": true,
        "lib_rs": true
      },
      {
        "path": "/Users/dangzihao/Veltrix-Universalis/prisma-core",
        "exists": true,
        "lib_rs": true
      }
    ],
    "objects_supported_host": [
      "Composition.prisma",
      "Workspace.prisma",
      "ModuleState.prisma"
    ],
    "sovereign_api": "NOT_WIRED"
  },
  "note": "No prisma-core copied into Fabric repo."
}
```
