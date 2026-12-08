# SDK-COMPATIBILITY-MATRIX

| Component | Expected reuse | FOUNDATIO host status | Native status |
| --- | --- | --- | --- |
| V-ID | Module/app subjects | Stand-in HMAC identity | BLOCKED |
| V-Package | Manifest/sign/version | Manifest JSON + HMAC | BLOCKED |
| V-Permission | Grants | PermissionService generations | BLOCKED |
| V-IPC | Calls | In-process handlers | BLOCKED |
| V-Event | Events | Not wired | BLOCKED |
| V-Theme | Visual | Docs only | BLOCKED |
| Prisma | State objects | *.prisma JSON candidates | BLOCKED / not SOVEREIGN |
| Persona | Smart modules | Deferred (no paid models) | BLOCKED |
| UEC | Composition subject | CompositionRecord | BLOCKED |
| UECS | Typed caps | CapabilitySpec | BLOCKED |
| Federation FOEDUS | Cross-domain modules | Not started | BLOCKED |
| Bridge | External apps | Not started | BLOCKED |
| VHub | Dev tasks | Manual Hub sync | n/a |
| Evolutio Core | Version evolution | Not integrated | BLOCKED |
| VTX | Metering | Not required for local modules; live_market=0 | BLOCKED |
| VERITAS | Acceptance | Handoff prepared | Independent |

Romantica 13 SDK list (FOUND): V-ID, V-Memory, V-Vault, V-Drive, V-IPC, V-Event, V-Agent, V-Task, V-Permission, V-Audit, V-Sync, V-Theme, V-Package.
