# DYNAMIC-COMPOSITION-ALTERNATIVES

Three architectures scored 1–5 (host-bridge conditions; Native BLOCKED):

| Arch | Safety | Dynamic | Txn | Revoke | Conc | Recover | Native port | Maint |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A Static Bounded DAG | 5 | 2 | 4 | 4 | 4 | 3 | 4 | 5 |
| B Versioned Composition Graph | 4 | 5 | 5 | 4 | 3 | 4 | 3 | 3 |
| C Event-Driven Transactional | 4 | 5 | 5 | 5 | 3 | 5 | 2 | 2 |

No winner pre-declared. Code: `fabric/universalis/alternatives.py`.
