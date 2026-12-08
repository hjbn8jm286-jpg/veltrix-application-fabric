# FABRIC-ARCHITECTURE

**Version:** 0.1.0-foundatio  
**Runtime tier:** host-bridge  
**Native:** BLOCKED this round  

## Mission

Application Fabric is VOS system-level application organization infrastructure. It is not a widget toolkit, not a webpage low-code builder, and not only a window layout manager.

Traditional monolithic apps remain supported. Decomposition is opt-in via developer declaration + user authorization.

## Logical objects

| Object | Role | Process model |
| --- | --- | --- |
| Application | Complete app package | May host one or more modules |
| Module | Composable functional unit | Logical subject; not required to be its own OS process |
| View | Interactive surface | Layout rectangle in workspace |
| Capability | Typed callable interface | UECS-shaped name/in/out/permissions |
| State | Persistable module state | ModuleState.prisma candidate |
| Composition | Multi-module compound app | Stable Composition ID + edges |
| Workspace | User organization of modules | Workspace.prisma candidate |

Security boundaries in FOUNDATIO host-bridge are enforced by:

1. signed manifests (HMAC stand-in for V-Package/V-ID)
2. explicit grants (declaration ≠ authorization)
3. generation-aware revoke that survives cold restore
4. per-module state bags (layout cannot mutate function state)
5. crash containment (one handler fault marks that module crashed; others continue)

## Reuse map (not reimplemented)

| System | Fabric use |
| --- | --- |
| V-ID | Subject IDs for modules/apps (host stand-in now) |
| V-Package | Manifest packaging vocabulary |
| V-Permission / Capability | Grant/revoke/check |
| V-IPC / V-Event | Future native wiring; host handlers today |
| V-Theme / AESTHETICA | Visual norms — out of FOUNDATIO code scope |
| Prisma | Composition/Workspace/ModuleState candidates (JSON *.prisma host objects; NOT SOVEREIGN claim) |
| Persona / UER | Deferred; AI modules not required in Phase 1 |
| UEC / UECS | Composition identity + typed capability interfaces |
| Federation / Bridge | Phase 4; mark BLOCKED if unavailable |
| VHub / Evolutio / VTX / VERITAS | Tasking / evolution / metering / acceptance |

## Phase map

0 FUNDAMENTUM → 1 FOUNDATIO → 2 COMPOSITIO → 3 NATIVITAS → 4 FEDERATIO → 5 UNIVERSAL FABRIC

This repository freezes Phase 0–1 host evidence only.
