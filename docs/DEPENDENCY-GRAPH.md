# DEPENDENCY-GRAPH

Supports serial edges, parallel members without edges, conditional `mode/condition` fields (stored), multi-input/multi-output adjacency, independent modules, crash→WAITING dependents.

Rejects: graph cycles among modules; nested composition cycles; edges to non-members.

Resource bound: capability/module `resource_limits`; duplicate side-effectful invocation within a pipeline run token refused.
