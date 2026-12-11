# Intake Brief

Purpose: frame the migration before any code reading. Gate G0 blocks Phase 1 until every section is filled.

## System Boundary
- System name: order-pricing-legacy
- In scope: the stdin/stdout pricing calculation in `00-legacy-source/pricing.py`, its twelve characterization fixtures, and its modern replacement under `04-modernized-output/`.
- Out of scope: invoicing persistence, payment, customer account management, carrier integration beyond the shipping fee rules already embedded in the script.
- External dependencies: none at runtime. Python 3 standard library only. Input arrives as one JSON document on stdin; output is one JSON document on stdout.

## Service Continuity
- Availability requirement: the pricing command must answer for every order document the legacy script accepts; batch replay of historical orders is the continuity test.
- Forbidden windows: month-end billing runs; the modern replacement must reproduce historical totals before any cutover.
- Tolerated interruption: none for behavior. A different total on a replayed order is a failed migration.

## Target Stack
- Current stack: Python 3 procedural script, float-facing money helper with decimal-string rounding, module-level mutable configuration.
- Target stack: Python 3 package (`pricing` with `money`, `models`, `calculator`, `cli` modules), standard library only, `decimal.Decimal` money values.
- Equivalence level: strict iso-functional. Every monetary output must match the legacy output to the cent on all fixtures and on differential inputs.

## Domain Owners
| Domain | Owner | Validation role |
| --- | --- | --- |
| Pricing and VAT | Domain owner (pricing) | Approves business rules, quirks and parity |
| Shipping | Domain owner (pricing) | Approves Corsica and free-shipping rules |
| Release | Domain owner (pricing) | Approves cutover after shadow proof |

## Secrets Policy
- Secrets are never copied into a deliverable: agreed.
- Redaction tool used: `scripts/legacy-scan.py` (redacts by location, never prints a value).
- Escalation contact for an exposed secret: the domain owner. The one credential-shaped string in the legacy source is fictional, labeled as a test key, and stays confined to `00-legacy-source/`.

## Success Criteria
- All twelve fixtures reproduce the legacy totals exactly with the modern implementation.
- Every `BR-001` to `BR-008` rule has a named modern test.
- Differential run reports zero unaccepted mismatches.
- No quirk is removed without a signed ledger decision.
