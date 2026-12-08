# COMPOSITION-STATE-SPEC

## Sovereign objects

| Object | Default partition | Notes |
| --- | --- | --- |
| Composition | public | Definition / members / edges |
| Workspace | public | Workspace metadata |
| Module State | private | Per-module bags |
| Capability Reference | private | Declared caps |
| Dependency Graph | private | Nodes/edges |
| Authorization Reference | restricted | Historical only — not a live credential |
| Layout | public | Rects; still subject to vista rules when projected |
| Execution Evidence | restricted | Digests / derived reports |

## Historical vs live authority

- Saved Authorization Reference **must not** bypass Prisma `grant`/`revoke`.
- Differential vistas use `Container::project(subject)` — unauthorized partitions omitted server-side.
- Module invisible ≠ module nonexistent; plaintext withheld.

## Cold restore

Re-open the same `.prsm` + `.auth`. Revokes remain effective. Missing auth witness → safe deny.
