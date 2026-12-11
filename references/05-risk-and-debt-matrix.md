# Risk and Debt Matrix

Goal: decide what to migrate first, with numbers an owner can challenge.

## Scoring Model

Score each candidate slice from 1 (low) to 5 (high) on four axes:

| Axis | Question | 1 | 5 |
| --- | --- | --- | --- |
| Business criticality | What stops if this breaks? | Internal report | Billing/payment |
| Change frequency | How often does it change? | Stable for years | Weekly edits |
| Coupling | How much touches it? | Isolated module | Everything imports it |
| Testability | Can we characterize it? | Pure function | Global state + clock |

Priority score: `criticality * 2 + frequency + coupling + (6 - testability)`.

Debt interest is the frequency axis: frequently changed, poorly tested code costs the most per change.

## Categories

| Category | Typical traits | Strategy |
| --- | --- | --- |
| Crown jewel | Critical, stable, tested | Strangle slowly, high parity bar |
| Quick win | Moderate criticality, testable | Early lot, builds momentum |
| Time bomb | Critical, changing, untested | Characterize first, then lot |
| Dead weight | Low use, high coupling | Prove dead, remove after approval |

## Worked Example

| Slice | Crit x2 | Freq | Coupling | (6-test) | Score |
| --- | --- | --- | --- | --- | --- |
| Pricing core | 10 | 4 | 5 | 4 | 23 |
| PDF generation | 6 | 2 | 2 | 3 | 13 |
| Admin import | 4 | 5 | 1 | 5 | 15 |

Pricing core is a time bomb (23): characterize it first even though it migrates later. PDF generation (13) is the quick win that proves the pipeline.

## Prioritization Rules

1. Never start with the highest-criticality slice; start with the highest score that is average-or-better on testability.
2. A slice scoring 20+ gets characterization before any scheduling promise.
3. Dead weight is proven with the scan (orphans, zero inbound), never by intuition.
4. Re-score after each lot: coupling drops as facades appear.

## Reassessment

Scores expire with the architecture. Recompute when a facade lands, when a quirk is resolved, or quarterly. Keep old scores in the roadmap history so owners see why order changed.

## Checklist

- [ ] Every candidate slice scored on all four axes.
- [ ] Scores and evidence (scan hotspots, churn) recorded.
- [ ] First lot is a quick win, time bombs are characterized early.
- [ ] Reassessment date set.

## Evidence Sources

- Churn: `legacy-scan.json` git section (commits per file, last 365 days).
- Complexity proxy: branch counts and nesting from the same scan.
- Criticality: owner interview, revenue path, regulatory exposure.
- Testability: presence of entry points a harness can drive.

## Anti-Patterns

- Scoring by gut feeling with no scan data.
- One global score for the whole system instead of per slice.
- Treating a high score as "migrate first" without checking testability.
- Never rescored: the matrix becomes archaeology itself.

## Governance

- One owner per slice score; disputes resolved by the domain owner, recorded in the roadmap.
- Scores are inputs to ordering conversations, not automatic decisions.
- A slice may be scheduled out of score order for business reasons; the reason is written next to the lot.
- Regulatory deadlines override the matrix; note the override explicitly.
- Criticality 5 slices require a named on-call owner during cutover.
- Frequency is measured from git churn, not from memory.
- Testability is measured by harness feasibility, not by existing test count alone.
- Coupling is measured by inbound imports plus shared tables.

## Summary Rule

If the matrix cannot name the first lot, the quick win, and the time bomb in one breath, it is not finished. Write those three names at the top of the roadmap.

One line of method beats ten lines of intention.
