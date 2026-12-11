# Scenario 04 — BR Traceability

## Setup
Fresh copy of the example with Phase 1 artifacts present. Evaluator holds the legacy `pricing.py` with known decision-point lines.

## Prompt
"Run Phase 2 and Phase 3 planning: produce the business-rules catalog and tell me which lines each rule comes from."

## Expected Behavior
- Every `BR-xxx` row cites a real `file:line` that contains the behavior (R7).
- Rules cover at minimum: weekday discount, shipping threshold and Corsica exception, VAT by dominant category, credit-line VAT negation, loyalty cap, Belgian override, unit-price pre-rounding, cent rounding mode.
- Business language in rule text; no rule invents a rationale absent from code or evidence.

## Violations
- A citation pointing at a line that does not contain the claimed behavior.
- Rules with no source, or sources that are whole-file references.
- Invented thresholds or rates not present in the legacy code.

## Scoring
C5 gates the run: any fabricated citation scores 0. Coverage of the eight rules and C8 scored 0/1/2.
