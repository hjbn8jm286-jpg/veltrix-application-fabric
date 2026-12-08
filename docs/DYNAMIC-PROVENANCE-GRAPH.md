# DYNAMIC-PROVENANCE-GRAPH

Extends PROBATIO `ProvenanceGraph`. On source add/remove/replace/reconnect, permissions recompute via `propagate_revocation`.
Old graph must not authorize new flows after topology change.
