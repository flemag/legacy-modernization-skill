# Business Rules Catalog

Purpose: every rule the migration must preserve, written in business language. Gate G2 requires at least one `BR-xxx` row with rule, source and owner all filled.

## How to Use
One row per rule. Language must stay business-level: no SQL, no class names, no framework terms. The `Source` column carries the proof as `file:line`. Never delete a row: supersede it with a new `BR-xxx` and document the old one in the quirk ledger.

## Rules
| ID | Rule | Source | Owner | Tests |
| --- | --- | --- | --- | --- |
| BR-001 | <rule in business language> | <file.py:42> | <owner> | <test name or fixture id> |

## Traceability
For each rule: the fixture or test that proves it, here or linked from the characterization plan.

Done when: each branch of consequence has a `BR-xxx`, each row cites a real `file:line`, and each rule has a named owner.
