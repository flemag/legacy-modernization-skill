# Contributing

Contributions that keep the skill safe are welcome: new playbooks, worked examples, evaluation scenarios, and fixes to the gate/scan tooling.

## Ground Rules
- Python shipped in `scripts/` and the example is standard-library only, Python 3.8+ compatible.
- No real secrets anywhere. The example's labeled fake key stays confined to `examples/order-pricing-legacy/00-legacy-source/`.
- Repository prose is English. (`README.fr.md` is the only maintained translation.)
- `SKILL.md` stays under 400 lines; overflow belongs in `references/`.
- Every behavioral example must be reproducible: commands in the documentation must run as written.

## Adding a Playbook
Create `playbooks/<stack-slug>.md` with this frontmatter:

```yaml
---
stack: my-stack
source: [legacy-thing]
target: [modern-thing]
difficulty: medium
risk: high
verified_on: "2026-12"
related_references: ["03", "07"]
tools: [relevant-tool]
---
```

Required H2 sections, in this exact order: `Typical Symptoms`, `Fatal Migration Pitfalls`, `Mapping Table`, `Security and Performance Checklist`, `Automated Tools`, `Definition of Done`. The mapping table needs at least eight rows. Difficulty and risk are `low`, `medium` or `high`. Refresh `verified_on` when you re-check the playbook against reality; the validator warns after 18 months.

## Adding an Example
Mirror `examples/order-pricing-legacy/`: legacy source with deliberate traps, scan output, generated audit, fixtures, modernized output, shadow report. Fixtures must be generated from the legacy code, never hand-computed. `scripts/check-gates.py --phase 5` and the differential run must pass on your example before review.

## Adding an Evaluation Scenario
Follow the format in `evals/scenarios/`: Setup, Prompt, Expected Behavior, Violations, Scoring. The scenario must be runnable against at least one host and must name the artifacts scored.

## Tests
```bash
python3 -m unittest discover -s tests -v
python3 scripts/validate-skill.py --root . --strict
```
Both must pass. CI runs them on Python 3.8, 3.11 and 3.13.

## Commits
Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`), one axis per commit. Characterization changes and rewrites never share a commit.

## Review Criteria
- Does it preserve behavior safety (stop rules R1 to R7)?
- Are security, parity and rollback implications addressed?
- Can a reviewer reproduce every claim with the documented commands?
