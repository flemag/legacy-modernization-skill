# Archaeology Report

Purpose: describe what the legacy system actually does, proven by `fichier:ligne` citations. Gate G1 requires this report, a populated `legacy-scan.json`, and no application change.

## Scope
- Repository root: <path>
- Scan output: <path to legacy-scan.json>
- Date range of git churn: <range>

## Entry Points
| Entry point | Location | Trigger |
| --- | --- | --- |
| <entry> | <file:line> | <HTTP, cron, file, CLI> |

## Data Lifecycle
Describe each flow: input, mutation, storage, output. Cite `file:line` for every hop.

## Dependency Map
List internal modules and external services with the direction of each dependency.

## Dangerous Couplings
| Coupling | Location | Risk |
| --- | --- | --- |
| <global var, direct SQL in view, silent catch> | <file:line> | <impact> |

## Dead Code
| Candidate | Evidence | Disposition |
| --- | --- | --- |
| <function or file> | <never called, unreachable branch> | <keep, characterize, or remove after approval> |

## Hotspots
Paste the top rows from `legacy-scan.md` (score = complexity x churn).

## Mermaid Flow
```mermaid
flowchart TD
  A[<entry>] --> B[<core logic>]
  B --> C[<storage or output>]
```

## Open Questions
- <question needing a domain owner>

Done when: every claim cites `file:line`, the diagram matches the code, and no application file was modified.
