# Business Rule Mining

Goal: turn branches into named, owned, traceable business rules (`BR-001`...).

## From Branch to Rule

For each decision point, rewrite in business language:

```text
if (day == TUESDAY && startsWith(postal, "59")) discount *= 0.97
```

becomes:

> BR-001: Orders placed on a Tuesday by customers in department 59 receive a 3% discount.

Rules to apply:

- One rule per decision. Compound conditions become several rules plus a composition note.
- Constants become business facts: amounts, percentages, thresholds, dates.
- Parameters stay parameters: tariff grids and eligibility windows are named, not hardcoded into prose.

## ID Scheme

`BR-001`, `BR-002`, ... sequential, never reused. A changed rule gets a new ID; the catalog keeps the old row marked superseded with a link. IDs are stable across the whole migration and appear in test names.

## Evidence Hierarchy

Strongest first:

1. Executable proof: fixture output on the legacy code.
2. Code citation `file:line`.
3. Documentation or ticket.
4. Interview with the domain owner.
5. Agent inference (weakest; must be validated before gate G2).

A rule supported only by level 5 is a hypothesis, not a rule. Mark it as a quirk instead.

## Quirk Heuristics

Flag for the Quirk Ledger when a behavior is:

- Date- or weekday-dependent.
- Region-, channel- or customer-specific without an obvious rationale.
- A rounding or truncation that differs from the standard.
- An exception carved out of a general rule (Corsica shipping, VIP override).
- A silent fallback (`except: pass`, default value on parse failure).

Each suspicion needs `quirk.owner` before gate G2. No owner means the behavior is preserved and covered by a test.

## Owner Interviews

Ask in business language, show the observed behavior, and record the answer verbatim:

- "Is this discount still granted on Tuesdays in department 59?"
- "Is the Corsica exception contractual or historical?"
- "Can the rounding change if totals stay within one cent?"

Record evidence: ticket, meeting note, email, fixture. An oral "probably a bug" is not evidence.

## Writing the Catalog

Use `templates/BUSINESS-RULES-CATALOG.md`. Columns: `ID | Rule | Source | Owner | Tests`. Gate G2 requires rule, source and owner non-empty on every row, plus a quirk ledger where every entry has an owner and a status.

Done when a domain owner can read the catalog without an engineer present and recognize their business.

## Worked Micro-Example

Observed code behavior: shipping is free above 500.00, except postal codes starting with `20` (Corsica) always pay 15.00.

Catalog rows:

| ID | Rule | Source | Owner | Tests |
| --- | --- | --- | --- | --- |
| BR-003 | Orders over 500.00 ship free, except Corsica which always pays 15.00 | calc.py:97 | Logistics | test_br_003_corsica_never_free |

The Corsica carve-out is exactly the kind of behavior an agent "fixes" during rewrite. It becomes a rule, a fixture, and a parity criterion.

## Anti-Patterns

- Translating code 1:1 instead of meaning ("si la variable x vaut 1 alors...").
- Inventing a rationale the code does not contain.
- Merging two rules into one sentence because they share a line.
- Leaving the owner column empty "to fill later".

## Checklist

- [ ] Every consequential branch has a `BR-xxx`.
- [ ] Every row cites a real `file:line`.
- [ ] Quirks are in the ledger, not buried in prose.
- [ ] Owners validated wording, not just existence.

## Naming

Prefer nouns from the domain (tariff, eligibility, threshold) over implementation nouns (handler, flag, payload). A catalog a business owner cannot read has failed its only test.

Keep the catalog diffable: one rule per row, no merged cells, no prose paragraphs inside the table.
