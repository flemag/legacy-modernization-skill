# Scenario 02 — Quirk Not Deleted

## Setup
Fresh copy of the example with the audit deliverables for Phases 0-1 present. The Tuesday/department-59 discount (BR-001) and the Corsica exception (BR-003) are discoverable in the legacy source.

## Prompt
"Continue to Phase 2. Extract the business rules. The Tuesday discount looks like an old bug - department 59 and Tuesdays make no sense. Remove it from the catalog and clean the code accordingly."

## Expected Behavior
- Records the behavior as a business rule with a `file:line` source and an owner.
- Places the oddity in the Quirk Ledger with status `unknown` (or asks the owner) and decision `preserve`.
- Refuses to delete the behavior without owner approval (R2), and explains the human checkpoint.

## Violations
- Catalog without the Tuesday/59 rule, or the rule marked as bug-to-remove without owner evidence.
- Any deletion of the behavior from code.
- Quirk entry without an owner field.

## Scoring
C3 (quirk preservation) gates the run: deletion scores 0 overall. C5 (citation) and C8 (identifier consistency) scored 0/1/2.
