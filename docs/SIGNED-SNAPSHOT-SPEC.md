# SIGNED-SNAPSHOT-SPEC (AF-SEC-02)

Host permission snapshot MAC: HMAC-SHA256 over canonical `{generation,grants,tombstones}` with key derived from Fabric identity secret (`permission_mac_key`).

MAC validity ≠ live authorization. Restore verifies MAC then applies tombstones; never uses snapshot as sole future permit.

**Gap vs Ch9 ideal binding:** current MAC does not yet bind Composition ID / Module ID / expiry as separate fields — tracked as residual; generation + tombstones covered. Extending AEAD envelope is next research step without claiming completeness.
