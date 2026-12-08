# DATA-PROVENANCE-GRAPH

`ProvenanceGraph` records source → transform → derived/index/summary/report with partition + auth_generation.

**Anti-leak:** `view_for(subject)` omits unauthorized nodes and dangling private parents; digests/body_len stripped for non-owners.

Must not become a covert channel for invisible data inference.
