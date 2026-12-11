# Migration Roadmap

Purpose: cut the migration into independent vertical lots, each reversible. Gate G4 requires every lot to declare a feature flag, a rollback path and parity criteria.

## Lots
| ID | Scope | BR | Flag | Rollback | Parity |
| --- | --- | --- | --- | --- | --- |
| LOT-01 | <vertical slice> | BR-001 | <feature flag> | <route back to legacy> | <criteria> |

One lot = one axis of change. The characterization test commit and the rewrite commit stay separate.

## Parity Criteria
Per lot: BR coverage required, tolerated output differences, performance budget, error-rate ceiling.

## Rollback
How to disable the flag, how to route traffic back, data compatibility in both directions, and the last rollback drill date.

## Schedule
| Lot | Window | Owner | Validation |
| --- | --- | --- | --- |
| LOT-01 | <dates> | <owner> | <gate or review> |

Done when: every lot is independently shippable and reversible, and a human approved the cutting plan.
