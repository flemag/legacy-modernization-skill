# Shadow Report — order-pricing-legacy

## Method
Both implementations were executed side by side on the twelve characterization fixtures: the legacy command `python3 00-legacy-source/pricing.py` and the modern command `python3 04-modernized-output/pricing/cli.py`, driven by `scripts/diff-behavior.py` with zero numeric tolerance. The modern output was compared against the golden-master `expected` values recorded from the legacy code in Phase 3. Full machine-readable evidence: `03-fixtures/diff-report.json` (`unaccepted_mismatches: 0`, `accepted_mismatches: 0`).

## Results
| Case | Input class | Legacy total | Modern total | Status |
| --- | --- | --- | --- | --- |
| 01-nominal | Wednesday baseline | 129.90 | 129.90 | match |
| 02-tuesday-59 | BR-001 weekday discount | 126.30 | 126.30 | match |
| 03-tuesday-other | BR-001 negative | 129.90 | 129.90 | match |
| 04-corsica-over-500 | BR-003 Corsica exception | 735.00 | 735.00 | match |
| 05-boundary-500 | BR-003 exactly at threshold | 609.90 | 609.90 | match |
| 06-food-vat | BR-004 food rate | 115.40 | 115.40 | match |
| 07-books-vat | BR-004 books rate | 129.90 | 129.90 | match |
| 08-mixed-dominant | BR-004 dominant line | 273.90 | 273.90 | match |
| 09-credit-line | BR-005 credit note | -110.10 | -110.10 | match |
| 10-loyalty-cap | BR-006 threshold | 119401.20 | 119401.20 | match |
| 11-belgian-hardware | BR-007 Belgian rate | 130.90 | 130.90 | match |
| 12-accented-zero-qty | UTF-8 names, zero quantity | 73.20 | 73.20 | match |

## Adversarial Inputs Tried
- Zero-quantity line mixed with a real line (fixture 12): amount 0.00, never dominant for VAT. Match.
- Accented customer names with mixed scripts (fixture 12): parsed identically. Match.
- Invalid `created_at` date: legacy silently drops the weekday discount; the modern edge test pins the same fallback. Match by unit test, intentionally not a golden fixture because golden fixtures pin valid business inputs only.
- Large amount 233333.31 subtotal: cent-exact under Decimal, pinned by an edge test.
- Empty items list: both implementations price an empty order (subtotal 0.00, standard shipping, hardware default rate on a zero base). Covered by the dominant-category default in both codebases; not a golden fixture because an empty order is outside the legacy input contract.

## Divergences
None. Zero accepted divergences were needed; the acceptance list stayed empty.

## Decision
Parity is proven at zero tolerance on the fixture set. QUIRK-002 and QUIRK-003 remain `unknown` in the ledger and are preserved identically by the modern code; their revalidation date is 2027-06-30. Legacy decommissioning in this example is a documentation step only: the legacy source stays in the repository as the golden-master reference.
