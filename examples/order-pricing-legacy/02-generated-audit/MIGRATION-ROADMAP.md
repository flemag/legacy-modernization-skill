# Migration Roadmap

Purpose: cut the migration into independent vertical lots, each reversible. Gate G4 requires flag, rollback and parity criteria per lot.

## Lots
| ID | Scope | BR | Flag | Rollback | Parity |
| --- | --- | --- | --- | --- | --- |
| LOT-01 | Money type and pricing core (`pricing/money.py`, `pricing/models.py`, `pricing/calculator.py`) | BR-001, BR-002, BR-003, BR-004, BR-005, BR-006, BR-007, BR-008 | pricing-v2 | Route callers back to the legacy CLI command; no data written by the new core | 8 of 8 BR tests green; 12 of 12 fixtures reproduced exactly |
| LOT-02 | CLI contract and shadow comparison (`pricing/cli.py`, differential run) | BR-001 to BR-008 (all) | pricing-shadow | Stop the shadow run; legacy path was never replaced | Differential report shows 0 unaccepted mismatches over the observation window |

One lot, one axis: LOT-01 changes arithmetic representation only. LOT-02 changes the delivery path and proves it. The characterization fixtures were committed before either lot (Phase 3), in their own commit.

## Parity Criteria
- Monetary outputs match legacy to the cent on all twelve fixtures.
- Differential generation (valid business inputs) shows zero unaccepted mismatches; any tolerated difference must be listed here with its field and bound. None is currently tolerated.
- Performance: the modern CLI answers a single order in under one second on the reference machine, same order of magnitude as legacy.
- Every BR identifier maps to a named test (see BR-COVERAGE.md).

## Rollback
- LOT-01: flip routing away from the modern core. The core writes nothing; rollback is a routing decision.
- LOT-02: stop the shadow comparison. Legacy remains the only path that ever served traffic in this example.
- Drill evidence: the differential run in Phase 5 was executed against both CLIs from the same fixtures, which exercises the legacy path as fallback.

## Schedule
| Lot | Window | Owner | Validation |
| --- | --- | --- | --- |
| LOT-01 | Week 1 | Domain owner (pricing) | Gate G4, then BR test suite |
| LOT-02 | Week 1 to 2 | Domain owner (pricing) | Gate G5, shadow report sign-off |

Done when both lots are closed and the legacy module is decommissioned in its own commit after the observation window.
