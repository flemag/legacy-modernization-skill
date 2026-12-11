# Characterization Plan

Purpose: freeze current behavior before any rewrite (Michael Feathers). Gate G3 requires `legacy_tests_passed: 100` and at least one JSON fixture. Characterization tests describe what the code does today, not what it should do.

## Harness
How the legacy code is executed without modification: <command, inputs, outputs>.

## Datasets
- Nominal cases: <count and location>
- Boundary cases: <null, leap dates, negative amounts, non-ASCII>
- One case per BR: <mapping table or link>

## BR Coverage
| BR | Fixture or test | Legacy result |
| --- | --- | --- |
| BR-001 | <case id> | <expected output> |

## Non-testable Behavior
Clock, randomness, I/O and external services: state the substitution for each (fixed clock, seeded RNG, stub, recorded fixture).

## Gate G3 Evidence
legacy_tests_passed: <0-100 before execution, 100 required>
Number of fixtures: <count>
Command and output location: <command>

Done when: 100% of characterization tests pass on the legacy code and every `BR-xxx` has at least one fixture.
