# COMPOSITION-CLOSURE-INVARIANTS

Executable via `ClosureState` / `assert_closure`:
- kinds never expand under join (intersection; union is negative mutant)
- revoke clears effective kinds
- identities unique
- resource_units bounded (`allocate` limit)

Negative: `union_instead_of_intersect` detected by `no_expansion`.
