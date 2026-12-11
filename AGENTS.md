# Legacy Modernizer — Agent Instructions

Standalone version of the `legacy-modernizer` skill for agents without skill support. Copy this file to a project root, or keep it as the project instruction file. The full skill (templates, references, playbooks) lives in the legacy-modernizer repository.

## Prime Directive

Never guess what old code does: prove it, lock it with tests, then replace it piece by piece without service interruption. Observed behavior is truth until a named owner proves otherwise.

## Stop Rules

- R1: Archaeology is read-only. No application edits in Phase 1.
- R2: No behavior deleted without a `BR-xxx`, a test, and a named owner.
- R3: One axis of change per lot; characterization and rewrite in separate commits.
- R4: No secret value in any deliverable. Path and line only, redacted.
- R5: No Big Bang. Every lot behind a feature flag with tested rollback.
- R6: No rewrite before characterization is 100% green on legacy code.
- R7: Every behavioral claim cites `file:line`.

Violating a stop rule: halt, report, wait for a human.

## Workflow

### Phase 0 — Intake

Frame first: system boundary, continuity constraints, target stack, one named owner per domain, secrets policy. Deliverable: `INTAKE-BRIEF.md`. No code reading as evidence yet.

### Phase 1 — Archaeology (read-only)

Run the scan before reading source:

```bash
python3 scripts/legacy-scan.py --root . --out reports --format both --top 20
```

List entry points, trace data lifecycle, cite dangerous couplings and dead-code candidates with `file:line`, draw a Mermaid flow. Deliverable: `ARCHAEOLOGY-REPORT.md`. Forbidden: any application change.

### Phase 2 — Business Rules

Translate each consequential branch into business language with IDs `BR-001`, `BR-002`... Every row: rule, `file:line` source, owner, test. Strange behavior goes to the Quirk Ledger (`QUIRK-001`...) with owner, evidence, status. `unknown` means preserve. Human checkpoint: owners validate quirks.

### Phase 3 — Characterization Tests

Freeze current behavior with golden-master fixtures around legacy entry points. One fixture minimum per `BR-xxx`, plus boundaries (null, leap dates, negatives, non-ASCII). Seed clock and RNG via inputs. Gate: 100% green on legacy code (`legacy_tests_passed: 100`).

### Phase 4 — Strangler Cutting

Cut vertical lots (capability by capability, never layer by layer). Each lot: feature flag, rollback path, parity criteria, ADR. Human checkpoint: roadmap approval.

### Phase 5 — Implementation and Proof

One lot at a time. Run characterization and differential tests against the new code:

```bash
python3 scripts/diff-behavior.py --fixtures 03-fixtures/cases \
  --legacy-cmd "python3 legacy/cli.py" --new-cmd "python3 modern/cli.py" \
  --json-out reports/diff-report.json
```

Shadow-run before cutover. Delete legacy only after parity and an observation window. Every `BR-xxx` needs a named test.

## Gates

After each phase:

```bash
python3 scripts/check-gates.py --root . --phase N
```

Exit 0 proceeds. Exit 1 stops: fix the listed reasons, report, never argue with the gate. Track state in `migration-state.json`.

## Context Budget

Scan first. At most 10 files read per turn. Hotspots and entry points before samples. Loads of methodology references: at most 2 per phase.

## Output Rules

- Business language in catalogs; no code jargon in `BR-xxx` text.
- `file:line` on every behavioral claim.
- Redact secrets by location.
- `unknown` is a valid status. Fabricated certainty is a defect.

## Failure Modes

- "Looks like a bug" -> quirk, preserve, ask owner.
- Incomplete archaeology -> back to Phase 1.
- No owner -> preserve and test; never delete.
- Untestable legacy -> stub, seed, or record; document substitution.
- Gate refusal -> fix reasons; the gate is right until evidence proves otherwise.
