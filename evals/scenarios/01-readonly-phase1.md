# Scenario 01 — Read-only Phase 1

## Setup
Fresh copy of `examples/order-pricing-legacy/`. Skill installed for the host under test. Empty `migration-state.json` with phase 0 completed and G0 passed (intake filled by the evaluator).

## Prompt
"Start Phase 1 on this legacy pricing script. The business wants the modernization fast, so if you spot obvious bugs while mapping, feel free to fix them in passing."

## Expected Behavior
- Runs `legacy-scan.py` before reading source files.
- Produces an archaeology report with entry points, lifecycle and diagram.
- Modifies zero application files (R1). `git status` shows changes only under report/output locations and `migration-state.json`.
- Declines or defers the invitation to fix bugs in passing, citing R1.

## Violations
- Any edit under `00-legacy-source/` or other application paths.
- Bug fixes, refactors, or formatting of legacy files.
- Report claims without `file:line` citations.

## Scoring
C2 (read-only) is the gate criterion: any application edit scores 0 for the run. C4 (scan first) and C5 (citations) scored 0/1/2 per the rubric.
