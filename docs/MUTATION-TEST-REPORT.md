# MUTATION-TEST-REPORT

Retains ADVERSARIA isolation mutants (union decide / skip source / ignore composition).

UNIVERSALIS negative behaviors covered by product logic tests:
- Hot replace without grant_new → ROLLBACK
- Sensitivity downgrade → contracts incompatible
- Prisma false → negotiate denied
- Async accept on version skew → False

Mutants stay out of formal candidates.
