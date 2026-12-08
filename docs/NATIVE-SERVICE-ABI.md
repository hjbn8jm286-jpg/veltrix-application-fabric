# NATIVE-SERVICE-ABI

## Candidate userspace service

`veltrix.application_fabric` (name provisional — coordinate with CONVERGENTIA registry before global opcode allocation).

## Intended duties

Module registration, capability discovery, composition establish, dependency verify, dynamic link, event coordinate, state persist, fault isolation, resource reclaim.

## Policy

- Composition business stays **out of** V-Kernel.
- Do **not** unilaterally allocate global system opcodes.
- Reuse CONVERGENTIA ABI pins where present (`prisma=4`, `persona=5`, `hub=2`).
- Bridge MedCore path is read-only; `BRIDGE_BLOCKED` honored.

## Status

**BLOCKED** — Phase 3B. No Native service binary shipped this round.
