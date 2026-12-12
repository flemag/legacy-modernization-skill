---
name: legacy-modernizer
description: >
  Modernize legacy code safely. Use when migrating legacy PHP, VBA, jQuery,
  Java EE, .NET Framework, Python 2 or stored procedures to a modern stack,
  or when asked to audit, document or refactor code whose business logic is
  undocumented and must not change behavior silently.
license: MIT
version: 0.2.0
---

# Legacy Modernizer

Never guess what old code does: prove it, lock it with tests, then replace it piece by piece without service interruption.

## When to Use

- Legacy code (procedural PHP, VBA/Excel macros, jQuery monoliths, Java EE, .NET Framework, Python 2, PL/SQL or T-SQL) must move to a modern stack.
- Business logic is undocumented and lives only in the old code.
- The system is in production and behavior must stay identical during migration.
- An audit of a legacy repository is requested: entry points, couplings, dead code, risks.
- A "quick rewrite" is being considered and must be turned into a safe, auditable plan.

## When Not to Use

- Greenfield code with no production behavior to preserve.
- A product refonte where behavior change is the explicit goal and owners accept it.
- A one-line bug fix in otherwise understood code.
- Official framework migration tooling already covers the whole perimeter and a human drives it.

## Prime Directive

Observed behavior is truth until a named owner proves otherwise. Code that looks wrong may be a business rule, a contract, or a workaround for dead hardware. Preserve first, question second, remove last — with evidence.

## Stop Rules

| ID | Rule | Enforcement |
| --- | --- | --- |
| R1 | Phase 1 is strictly read-only. No application file changes. Writes only under `reports/` and `migration-state.json`. | `check-gates.py` phase 0 read-only check, `git status` |
| R2 | No legacy behavior is deleted without a `BR-xxx`, a test, and a named owner. | Gates G2 and G5 |
| R3 | One axis of change per lot. Characterization commit and rewrite commit stay separate. | Roadmap review, commit history |
| R4 | No secret value ever appears in a deliverable. Locations only, redacted. | `legacy-scan.py` redaction, `validate-skill.py` hygiene |
| R5 | No Big Bang. Every lot ships behind a feature flag with a tested rollback. | Gate G4 |
| R6 | No rewrite before characterization tests are 100% green on the legacy code. | Gate G3 (`legacy_tests_passed: 100`) |
| R7 | Every behavioral claim cites `file:line`. Uncited claims do not exist. | Gate G2 source column |

Violating a stop rule is a stop-the-line event: halt, report, get a human decision. Never rationalize a violation as efficiency.

## Workflow

### Phase 0 — Intake

- Objective: frame the migration before reading code.
- Allowed: interviews, constraint gathering, naming owners.
- Forbidden: reading source as evidence, proposing a target architecture.
- Deliverable: `INTAKE-BRIEF.md` (see `templates/`).
- Gate G0: boundary, continuity constraints, target stack, owners, secrets policy — all filled, no placeholders.

### Phase 1 — Archaeology (read-only)

- Objective: prove what the system does today.
- Allowed: run the scan, read hotspots and entry points, draw the flow diagram.
- Forbidden: any application edit, running tests against production data.
- Deliverable: `ARCHAEOLOGY-REPORT.md` + `legacy-scan.json`.
- Gate G1: report complete, diagram present, hotspots prioritized, tree clean outside `reports/`.

Start with the deterministic scan — never read a monolith blind. For spreadsheets (`.xlsx`/`.xlsm`) the generic scan sees only a binary blob: run `scripts/excel-scan.py --file <workbook>` instead, and treat stored cell values (not displayed values) as the characterization truth:

```bash
python3 scripts/legacy-scan.py --root . --out reports --format both --top 20
```

### Phase 2 — Business Rule Mining

- Objective: translate every consequential branch into `BR-001`... in business language.
- Allowed: interviews, quirk hunting, catalog writing.
- Forbidden: fixing "bugs", deleting odd behaviors, writing code.
- Deliverable: `BUSINESS-RULES-CATALOG.md`, `QUIRK-LEDGER.md`.
- Gate G2: every rule has source and owner; every quirk has owner and status. **Human checkpoint: owners validate quirks here.**

### Phase 3 — Characterization Tests

- Objective: freeze current behavior (golden master) before touching it.
- Allowed: harness around legacy entry points, fixtures, differential setup.
- Forbidden: modifying legacy logic to make testing easier.
- Deliverable: `CHARACTERIZATION-PLAN.md`, fixtures (at least one per `BR-xxx`).
- Gate G3: `legacy_tests_passed: 100` on the legacy code.

Seed the clock and RNG through inputs. Document every non-testable behavior and its substitution.

### Phase 4 — Strangler Cutting

- Objective: cut the migration into independent vertical lots.
- Allowed: facade design, flag definition, ADR writing.
- Forbidden: Big Bang planning, layer-by-layer rewrites.
- Deliverable: `MIGRATION-ROADMAP.md`, ADR per structural decision.
- Gate G4: every lot declares flag, rollback, parity criteria. **Human checkpoint: roadmap approval here.**

### Phase 5 — Implementation and Proof

- Objective: replace one lot at a time, prove equivalence.
- Allowed: modern code per lot, differential runs, shadow runs.
- Forbidden: second lot before the first proves parity; deleting legacy before the observation window.
- Deliverable: modern code + tests, `diff-report.json`, shadow report.
- Gate G5: zero unaccepted mismatches, every `BR-xxx` covered by a named test, no `unknown` quirk removed.

## Gate Protocol

After each phase, run the gate and obey its exit code:

```bash
python3 scripts/check-gates.py --root . --phase N
```

- Exit 0: proceed.
- Exit 1: stop. Fix the listed reasons. Report status to the human. Do not proceed on intuition.
- Exit 2: usage error. Fix the invocation.

Update `migration-state.json` after every passed gate: phase, gate evidence, lots, open quirks. It is the memory that survives context loss.

## Context Budget

- Run `legacy-scan.py` before reading source files.
- Read at most 10 files per turn; hotspots and entry points first.
- Load at most 2 references per phase, chosen via `references/00-index.md`.
- Prefer scan JSON numbers over re-reading files to recompute them.

## Output Rules

- Business catalogs in business language. No SQL, class names or framework terms in `BR-xxx` text.
- Every behavioral claim cites `file:line` (R7).
- Secrets: path and line only, value redacted (R4).
- Deliverables follow `templates/` exactly; headings are gate-checked.
- State uncertainty explicitly. `unknown` is a valid status; a fabricated certainty is a defect.

## Human Checkpoints

Stop and wait for a human at three points:

1. End of Phase 0 — scope and owners confirmed.
2. Phase 2, quirks — each `unknown` quirk gets an owner decision.
3. End of Phase 4 — lot cutting and rollback plan approved.

## Known Failure Modes

1. **"This looks like a bug."** It may be BR-003. Record a quirk, preserve, ask the owner.
2. **Incomplete archaeology.** If entry points or data lifecycle are unproven, return to Phase 1. Guessing a flow is how rules get lost.
3. **No owner available.** Behavior stays `unknown`, preserved and tested. Absence of a human never authorizes deletion.
4. **Untestable legacy** (clock, network, global state). Stub, seed, or record fixtures; document the substitution in the characterization plan. If none is possible, escalate before Phase 4.
5. **Gate refusal.** The gate is right until proven wrong with evidence. Never argue with exit code 1; fix reasons.

## References

Method files, loaded on demand (see `references/00-index.md`):

- `01-code-archaeology.md` — cartography, couplings, dead code.
- `02-business-rule-mining.md` — branch to rule, quirk heuristics.
- `03-characterization-tests.md` — golden master, differential testing.
- `04-strangler-fig-patterns.md` — lots, flags, shadow runs, rollback.
- `05-risk-and-debt-matrix.md` — prioritization scoring.
- `06-automated-refactoring-tools.md` — codemods before manual rewrites.
- `07-parity-traps.md` — encodings, time zones, decimals, NULL, collation.

Stack specifics live in `playbooks/`. When a playbook exists for the stack, load it in Phase 4.
