# CAPABILITY-ALGEBRA

| Op | Semantics |
| --- | --- |
| Intersection | `compose_intersect` — kinds ∩ |
| Shrink | remove kinds; empty ⇒ None |
| No-expansion | `after ⊆ before` for effective kinds on join |
| Multi-source derived | all necessary sources must allow |

Joining a composition must **not** auto-grant peer module kinds (union enlarge forbidden).
