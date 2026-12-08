# COMPOSITIO-ARCHITECTURE

**Version:** COMPOSITIO 0.2.0  
**Base:** FOUNDATIO ce33395  
**Runtime:** host-bridge  
**Native EL0:** BLOCKED

## Mission
Evolve dual-module FOUNDATIO into a general dynamic composition runtime: join/remove/reconnect, typed edges, nested UEC compositions, hop-by-hop grants, atomic mutations, crash isolation, persistable state.

## Components
- `fabric/runtime.py` — module lifecycle + invoke
- `fabric/composition.py` — CompositionCoordinator (graph, nest, pipeline, derived artifacts, txn rollback)
- `fabric/compat.py` — capability/module interface ranges
- `fabric/prisma_adapter.py` — SOVEREIGN probe (PARTIAL/NOT_WIRED)
- Apps: Text Browse, Integrity Verify, Report Builder

## Non-goals
Not a window manager. Not a second Agent runtime. Not microkernel logic. Not Native PASS.
