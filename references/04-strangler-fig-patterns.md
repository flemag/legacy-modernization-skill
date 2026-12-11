# Strangler Fig Patterns

Goal: replace the legacy system slice by slice, with a working system at every step and no Big Bang.

## Vertical Slices

Cut by business capability, not by layer:

- Good: pricing calculation, PDF generation, authentication.
- Bad: all models, then all controllers, then all views.

Each slice is independently shippable, testable against its `BR-xxx` rules, and reversible.

## Compatibility Layer

Put a facade in front of the legacy entry point:

```text
caller -> router/flag -> legacy slice
                     -> modern slice
```

The facade owns: routing decision, input normalization, output shaping. Legacy quirks (encodings, formats) are absorbed here, not leaked into the new slice.

Adapters translate between legacy shapes and modern models in exactly one place per boundary.

## Feature Flags

One flag per lot, named in the roadmap (`pricing-v2`). The flag must flip routing in seconds, without deployment. Document for every lot: flag name, default state, owner, expiry date.

A flag without an expiry date becomes permanent architecture. Set the removal date when the lot ships.

## Shadow Runs

Execute modern code alongside legacy on real or replayed traffic, compare outputs, discard modern results:

```bash
python3 scripts/diff-behavior.py --fixtures 03-fixtures/cases \
  --legacy-cmd "python3 legacy/cli.py" --new-cmd "python3 modern/cli.py" \
  --json-out reports/diff-report.json
```

Classify every divergence: numeric tolerance, formatting, ordering, encoding, real bug. A divergence you cannot classify blocks the cutover.

## Rollback Drills

Rollback that was never exercised does not exist. For each lot, rehearsed at least once:

1. Flip the flag off.
2. Verify legacy output resumes.
3. Verify no data written by the modern slice breaks the legacy path.
4. Record duration and date in the roadmap.

## Database Transitions

- Expand, then migrate, then contract. Never rename or drop in the same release as replacement.
- Dual-write only with a reconciliation job and a divergence alert.
- Keep legacy columns readable by the old code until the lot is decommissioned.

## Progress Metrics

Track per lot: `BR-xxx` covered / total, fixtures green, shadow divergence rate, flag age. Report progress as lots closed, not lines rewritten: lines rewritten is an anti-metric that rewards Big Bang rewrites.

## Worked Micro-Example

Pricing CLI migration in two lots:

- LOT-01: money type + pricing core behind flag `pricing-v2`; rollback is the legacy CLI path; parity is 8/8 BR and 12/12 fixtures.
- LOT-02: CLI and shadow comparison; flag `pricing-shadow`; removal of legacy only after a clean shadow period.

## Checklist

- [ ] Every lot has flag, rollback, parity criteria (gate G4).
- [ ] Rollback drilled at least once per lot.
- [ ] Shadow period completed with zero unaccepted divergences (gate G5).
- [ ] Legacy slice removed only after parity and observation window.

## Failure Modes

- Facade that leaks legacy shapes into every modern caller.
- Flag per method instead of per lot (unreviewable matrix).
- Shadow run with no divergence budget: everything is "probably fine".
- Dual-write without reconciliation: two truths diverge silently.
- Removing the legacy slice the week it stops being called, before one full business cycle has passed.

## Decision Record

Each lot gets an ADR (`templates/ADR-TEMPLATE.md`) when it introduces a facade, dual-write, or a data migration. The ADR states the rejected alternative (usually Big Bang) and the reversal cost.

## Exit Criteria for a Lot

- Parity criteria met and evidenced.
- Shadow divergences classified and accepted in writing.
- Rollback drilled, flag expiry scheduled.
- Legacy code for the slice deleted in its own commit.
