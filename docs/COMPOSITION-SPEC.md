# COMPOSITION-SPEC

## Composition

- Stable `composition_id`
- `members[]` module IDs
- `edges[]` with `from`, `to`, `capability`
- Explicit `auth_grants` only; no automatic union of member permissions
- Cycle detection on edges (DependencyError)
- Dynamic detach returns module to independent RUNNING without duplicating side effects

## Workspace

- `workspace_id`, layouts per module, optional composition pointer
- Layout changes must not alter module functional state
- Save/restore via Workspace.prisma candidate

## UEC alignment

Composition is a compound subject identity at the logical layer. Member modules keep independent subjects. Authorization of the composition cannot exceed resource-owner grants.
