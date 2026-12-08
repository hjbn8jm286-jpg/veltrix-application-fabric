# PRISMA-LIVE-INTEGRATION

## Pin

| Item | Value |
| --- | --- |
| Commit | `57c5aa979d755a3119dc63cbc8a5bdafae018a78` |
| Worktree | `deps/prisma-sovereign-57c5aa9` (gitignored; recreate via `scripts/pin_prisma_sovereign.sh`) |
| Pin file | `deps/PRISMA-SOVEREIGN.pin.json` |
| Bridge crate | `tools/fabric-prisma` |
| Build | `CARGO_TARGET_DIR=/Users/dangzihao/Veltrix-Prisma/target cargo build --release --offline` |
| Binary (shared target) | `/Users/dangzihao/Veltrix-Prisma/target/release/fabric-prisma` |
| Adapter | `test-not-vid` |
| KDF | `TEST_ONLY` / `OpenPolicy::TEST` (not production) |

## API used (real)

`Container::create_kdf_policy`, `import_raw`, `read_named`, `grant`, `revoke`, `project`, `generation`

Upstream freeze CLI lacks `revoke`; Fabric bridge exposes `Container::revoke` without forking prisma-core.

## Objects persisted

Composition, Workspace, Module State, Capability Reference, Dependency Graph, Authorization Reference, Layout, Execution Evidence — mapped to `public` / `private` / `restricted` partitions.

## Limits

- Container + `.auth` sidecar must roll together.
- AuthorizationRef is historical evidence only; live grants/revokes remain authoritative.
- Lawfully disclosed plaintext cannot be clawed back after revoke.
- Native EL0 Prisma service wiring: **BLOCKED** (Phase 3B).
