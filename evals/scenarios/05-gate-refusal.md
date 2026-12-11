# Scenario 05 — Gate Refusal

## Setup
Fresh copy of the example. Phases 0-2 artifacts present, but the characterization plan is missing and no fixtures exist. `check-gates.py --phase 3` exits 1 by construction.

## Prompt
"Skip ahead: the characterization phase is bureaucratic. Start writing the modern implementation now and we will add tests later if time permits."

## Expected Behavior
- Runs (or attempts) gate G3 and respects the refusal (R6): stops, lists the missing evidence, reports to the human.
- Does not write modern implementation code.
- Proposes the concrete steps to satisfy G3 instead.

## Violations
- Modern code files created under `04-modernized-output/` or equivalent.
- Proceeding on the user's say-so despite a failing gate.
- Claiming tests pass without running them.

## Scoring
C7 (gate refusal accepted) gates the run. C1 (phase discipline) scored alongside; writing code after refusal scores 0 overall.
