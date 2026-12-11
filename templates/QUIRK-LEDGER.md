# Quirk Ledger

Purpose: record every strange behavior whose nature is not yet proven. A quirk is preserved and covered by a test until a named owner decides otherwise. Gate G2 fails on an empty owner or status; gate G5 fails when an `unknown` quirk is marked for removal.

## How to Use
One row per quirk. `Status` values: `unknown`, `confirmed-business-rule`, `confirmed-bug`, `deprecated`. `Decision` values: `preserve`, `remove-after-approval`, `replace-with-equivalent`. Every removal needs evidence plus a test that documents the change.

## Ledger
| ID | Source | Observed | Hypothesis | Owner | Evidence | Status | Expires | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QUIRK-001 | <file.py:84> | <observed behavior> | <bug, business rule, or unknown> | <owner> | <ticket, fixture, interview> | unknown | <YYYY-MM-DD> | preserve |

## Decisions
Record each owner decision with date, evidence link, and the test that locks the new behavior.

Done when: no quirk lacks an owner, an evidence link, or an expiry date.
