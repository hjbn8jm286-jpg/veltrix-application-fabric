# PORTABLE-CORE-SPEC

## Package

`fabric.portable` — version `0.3.0-nativitas`

## Responsibilities

- Composition graph & coordinator semantics (COMPOSITIO-proven)
- Module/app manifest validation
- Permission *call interface* (adapter supplies authority)
- Types: Capability, Layout, Lifecycle, Composition, Workspace

## Non-goals

- Not a second crypto/auth core
- Not a desktop compositor
- Not a microkernel service

## Adapters

| Adapter | Module | Role |
| --- | --- | --- |
| Host | `fabric.adapters.host` | JSON + live Prisma CLI |
| Native | `fabric.adapters.native` | EL0 scaffold; gate-driven BLOCKED |

Host regression suite remains independently runnable.
