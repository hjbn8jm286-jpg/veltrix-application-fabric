# DYNAMIC-COMPOSITION-SPEC

## Mutations (atomic)
`add_members` / `remove_members` / `set_edges` / `add_edges` / `replace_module`

Failure restores prior members/edges and appends `apply_rollback` evidence.

## Runtime behaviors
- Removed modules: edges dropped, event subscriptions cleared, optional `release_module_resources`
- Revoke: live grant deny + invalidate incident edges
- Nested: `nest(parent, child)`; cyclic nesting rejected; nesting does not copy grants
- Pipeline: topological serial execution with hop-by-hop READ/DATAFLOW/EXECUTE checks
