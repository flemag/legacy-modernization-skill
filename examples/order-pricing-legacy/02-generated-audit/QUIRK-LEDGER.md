# Quirk Ledger

Purpose: record every strange behavior whose nature is not yet proven. An unknown quirk is preserved and covered by a test until a named owner decides.

## How to Use
One row per quirk. Status values: unknown, confirmed-business-rule, confirmed-bug, deprecated. Decision values: preserve, remove-after-approval, replace-with-equivalent. Removal needs evidence plus a test that documents the change.

## Ledger
| ID | Source | Observed | Hypothesis | Owner | Evidence | Status | Expires | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QUIRK-001 | pricing.py:145 | A credit order (negative-quantity lines) negates its VAT amount, and shipping is still charged under the normal shipping rule | Business rule (credit-note accounting) | Domain owner (pricing) | Fixture 09-credit-line output on legacy code | confirmed-business-rule | 2027-06-30 | preserve |
| QUIRK-002 | pricing.py:121 | Subtotals above 100000.00 receive an extra 0.5 percent loyalty discount on top of any weekday discount | Unknown: wholesale contract term or historical one-off | Domain owner (pricing) | Fixture 10-loyalty-cap; code comment references a 2013 dispute with no attached document | unknown | 2027-06-30 | preserve |
| QUIRK-003 | pricing.py:140 | Belgian orders are taxed at 21 percent on dominant hardware lines while French orders use 20 percent | Unknown: contractual Belgian rate or leftover experiment | Domain owner (pricing) | Fixture 11-belgian-hardware; no contract in repository | unknown | 2027-06-30 | preserve |

## Decisions
- 2026-12-11, domain owner (pricing): QUIRK-001 confirmed as credit-note accounting; preserve with fixture 09-credit-line as its test.
- QUIRK-002 and QUIRK-003 remain unknown and preserved. Both expire 2027-06-30 for revalidation with sales and tax owners.

Done when no quirk lacks an owner, evidence, or expiry date.
