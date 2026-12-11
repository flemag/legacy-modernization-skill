# Business Rules Catalog

Purpose: every rule the migration must preserve, written in business language. Gate G2 requires rule, source and owner on every row.

## How to Use
One row per rule, business language only. The Source column carries the proof as `file:line` inside `00-legacy-source/pricing.py`. Tests name the modern test or the fixture case that pins the rule.

## Rules
| ID | Rule | Source | Owner | Tests |
| --- | --- | --- | --- | --- |
| BR-001 | Orders placed on a Tuesday by customers with a postal code starting with 59 receive a 3 percent discount on the subtotal | pricing.py:115 | Domain owner (pricing) | test_br_001_tuesday_59_discount, fixtures 02-tuesday-59 and 03-tuesday-other |
| BR-002 | Monetary amounts are rounded to cents, half-to-even, through the decimal form of the value | pricing.py:43 | Domain owner (pricing) | test_br_002_round_half_to_even |
| BR-003 | Shipping is free for subtotals above 500.00, except Corsica postal codes starting with 20 always pay 15.00; other orders pay 9.90 | pricing.py:129 | Domain owner (pricing) | test_br_003_corsica_never_free, fixtures 04-corsica-over-500 and 05-boundary-500 |
| BR-004 | One VAT rate applies to the whole order: 20 percent hardware, 5.5 percent food, 0 percent books, chosen by the line with the largest amount | pricing.py:74 | Domain owner (pricing) | test_br_004_mixed_cart_dominant_category, fixtures 06-food-vat, 07-books-vat and 08-mixed-dominant |
| BR-005 | Negative-quantity lines are credit lines: their amount and the resulting VAT are negative on a credit order | pricing.py:145 | Domain owner (pricing) | test_br_005_credit_line_negates_vat, fixture 09-credit-line |
| BR-006 | Subtotals above 100000.00 receive an extra 0.5 percent loyalty discount | pricing.py:121 | Domain owner (pricing) | test_br_006_loyalty_cap, fixture 10-loyalty-cap |
| BR-007 | Belgian orders tax dominant hardware lines at 21 percent instead of 20 percent | pricing.py:140 | Domain owner (pricing) | test_br_007_belgian_vat, fixture 11-belgian-hardware |
| BR-008 | Each unit price is rounded to cents before being multiplied by its quantity | pricing.py:101 | Domain owner (pricing) | test_br_008_unit_price_rounding |

## Traceability
Fixtures 01-nominal through 12-accented-zero-qty pin the eight rules on the legacy code (Phase 3). The modern test suite names one test per rule and the shadow report maps rule, test and fixture together.

Done when the domain owner has validated every row; validation of the two unknown quirks is recorded in the ledger.
