# BR Coverage — order-pricing-legacy

Traceability from each business rule to its modern test and its golden fixtures. Line numbers refer to the modern test files as committed.

| BR | Modern test | Location | Fixture cases |
| --- | --- | --- | --- |
| BR-001 | test_br_001_tuesday_59_discount | tests/test_br_coverage.py:44 | 02-tuesday-59, 03-tuesday-other |
| BR-002 | test_br_002_round_half_to_even | tests/test_br_coverage.py:60 | all fixtures (cent-rounded expected outputs) |
| BR-003 | test_br_003_corsica_never_free | tests/test_br_coverage.py:68 | 04-corsica-over-500, 05-boundary-500 |
| BR-004 | test_br_004_mixed_cart_dominant_category | tests/test_br_coverage.py:80 | 06-food-vat, 07-books-vat, 08-mixed-dominant |
| BR-005 | test_br_005_credit_line_negates_vat | tests/test_br_coverage.py:93 | 09-credit-line |
| BR-006 | test_br_006_loyalty_cap | tests/test_br_coverage.py:101 | 10-loyalty-cap |
| BR-007 | test_br_007_belgian_vat | tests/test_br_coverage.py:108 | 11-belgian-hardware |
| BR-008 | test_br_008_unit_price_rounding | tests/test_br_coverage.py:116 | modern test pins the rounded value directly |

Edge coverage beyond the golden fixtures: zero-quantity dominance, UTF-8 names, large-amount precision, and the invalid-date fallback, in `tests/test_edge_cases.py` lines 21, 30, 46 and 52.

Differential proof: `03-fixtures/diff-report.json` from `scripts/diff-behavior.py` at zero tolerance, summarized in `05-shadow-report/SHADOW-REPORT.md`. Result: 12 match, 0 unaccepted mismatches, 0 accepted mismatches.
