# MODULE-MANIFEST-SPEC

## Module manifest fields (required)

| Field | Meaning |
| --- | --- |
| module_id | Stable ID (no `/`, no `..`) |
| app_id | Owning application |
| version | Semver-like string |
| developer | Publisher identity string |
| signature | HMAC over canonical JSON excluding signature |
| capabilities | Non-empty typed capability list |
| dependencies | Module IDs |
| permissions_required | Declared needs (NOT grants) |
| resource_limits | Bounded resources; `request_root` rejected |
| state_schema | State format id |
| composable | Whether Fabric may split/compose |

## Application manifest

`app_id`, `name`, `version`, `developer`, `signature`, `modules[]`, `traditional_window_ok`, `decomposable`.

## Rules

1. Unsigned or forged manifests are rejected.
2. Declared `permissions_required` never auto-grant.
3. Malicious path-like module IDs are rejected.
4. Vocabulary aligns with V-Package status words used by Romantica (`live`/`linked`/`planned`) for future packaging; FOUNDATIO test apps use explicit composable modules instead of Shell registry mutation.
