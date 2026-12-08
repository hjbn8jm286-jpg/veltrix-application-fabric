# STATE-PERSISTENCE

## Candidate objects

| Object | Purpose |
| --- | --- |
| Composition.prisma | Members, edges, auth grant references |
| Workspace.prisma | Layouts + composition pointer + permission snapshot |
| ModuleState.prisma | Per-module functional state |

## Host implementation note

FOUNDATIO stores these as atomic JSON files under `data/runtime/**/prisma/` with `.prisma` suffix.  
This is a **host-bridge stand-in**, not Veltrix Prisma SOVEREIGN / Native EL0.

## Safety

- Secret-like keys (`secret`, `private_key`, `api_key`, `password`, `token`) refused on save
- Cold restore reloads permission snapshot including `revoked=true`
- Restore must not revive revoked access
- Not all files/executables are converted to Prisma
