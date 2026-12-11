# References Index

Load references on demand. Never load the whole set: each phase needs at most two files. This index is the dispatch table the agent reads before opening any reference.

## Load Rules

1. Scan first with `scripts/legacy-scan.py`. Read its report before opening source.
2. Load at most two references per phase, chosen from the table below.
3. Prefer the reference matching the current gate, not the most interesting one.
4. If a reference contradicts `SKILL.md`, `SKILL.md` wins and the contradiction is reported.

## Table

| File | Phase | Load when | Purpose |
| --- | --- | --- | --- |
| `01-code-archaeology.md` | 1 | Starting any migration | Cartography, entry points, data lifecycle, dead code |
| `02-business-rule-mining.md` | 2 | Extracting undocumented logic | Branch to rule translation, quirk heuristics |
| `03-characterization-tests.md` | 3 | Freezing current behavior | Golden master, harness, differential tests |
| `04-strangler-fig-patterns.md` | 4-5 | Cutting the migration | Vertical lots, flags, shadow runs, rollback |
| `05-risk-and-debt-matrix.md` | 0, 4 | Prioritizing lots | Scoring risk, debt and business criticality |
| `06-automated-refactoring-tools.md` | 4-5 | Before any manual rewrite | Codemods per stack, verification protocol |
| `07-parity-traps.md` | 2-5 | Any equivalence claim | Encodings, time zones, decimals, NULL, collation |

## Budget

| Context budget item | Limit |
| --- | --- |
| Files read per turn | 10 |
| References loaded per phase | 2 |
| Source files read fully | Only hotspots and entry points |

## Reading Order by Gate

| Gate | Read first | Read second |
| --- | --- | --- |
| G0 | `05-risk-and-debt-matrix.md` | This index |
| G1 | `01-code-archaeology.md` | `07-parity-traps.md` |
| G2 | `02-business-rule-mining.md` | `07-parity-traps.md` |
| G3 | `03-characterization-tests.md` | `07-parity-traps.md` |
| G4 | `04-strangler-fig-patterns.md` | `05-risk-and-debt-matrix.md` |
| G5 | `04-strangler-fig-patterns.md` | `06-automated-refactoring-tools.md` |

A reference is a method, not evidence. Evidence always comes from the target repository: scan output, `file:line` citations, fixtures, test runs.

## What "Loaded" Means

A reference counts as loaded only when the agent quotes its relevant section in a deliverable or applies its checklist. Opening a file without using it wastes context and violates the budget.

## Ruling on Conflicts

Between two references, the one whose phase is earlier wins for facts; the one whose phase is later wins for method. Between a reference and the target repository, the repository wins: references describe method, never the target system's behavior.

## Maintenance

When a playbook proves a reference wrong on real code, fix the reference in the same pull request and note the example that disproved it. Stale method is worse than no method.

## When No Reference Matches

If the phase table has no matching reference, the agent states the gap in the deliverable's open questions and proceeds with the template alone. Inventing method silently is forbidden; documenting a gap is not failure.

## Glossary

- Gate: a machine-checked condition on artifacts that must pass before a phase ends.
- Hotspot: a file ranking high on complexity weighted by churn.
- Quirk: an observed behavior whose business legitimacy is unproven.
- Golden master: recorded legacy output treated as truth for characterization.

## Common Mistakes

- Loading every reference up front "to be safe": forbidden, see budget above.
- Skipping the index and guessing file names: names are stable, use this table.
- Citing a reference as evidence for target-system behavior: references never prove facts.
- Loading a reference for a later phase early: method for Phase 4 during Phase 1 invites premature rewrite.

## Versioning

References change with the skill version. A deliverable should name the skill version it was produced with, in `migration-state.json`, so a reader can tell which method applied.

## Contributing a Reference

A new reference needs: a phase assignment in the table above, two sections of method (not examples of one stack), one worked micro-example, and cross-links to the template it feeds. Stack-specific method belongs in `playbooks/`, not here.

## Quick Dispatch Examples

- "Audit this PHP monolith" -> Phase 1: load `01`.
- "Extract the pricing rules" -> Phase 2: load `02`, then `07`.
- "Add safety before rewrite" -> Phase 3: load `03`.
- "Cut the migration into lots" -> Phase 4: load `04`, then `05`.
- "Prove equivalence" -> Phase 5: load `04`, then `06` if a codemod is used.
