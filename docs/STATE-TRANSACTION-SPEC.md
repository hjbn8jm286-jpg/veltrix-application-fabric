# STATE-TRANSACTION-SPEC

Layers:
- Module state (durable functional)
- Composition state (members/edges/nested/ephemeral)
- Temporary runtime (subscriptions, WAITING reasons, side_effect run keys)
- Persistent Workspace/Composition/ModuleState *.prisma JSON
- Current authorization snapshot (with revoked flags)
- Historical txn_log / revoked_edges evidence

Cold restore reloads grants including revoked=true. Old snapshots cannot revive revoked access.
