<div align="center">

<img src="docs/assets/banner.svg" alt="legacy-modernizer — modernize legacy code with an AI agent that proves behavior first" width="100%">

### Never guess what old code does. Prove it. Lock it. Replace it piece by piece.

**An agent skill that forces AI coding agents through a gated, evidence-based legacy modernization:** deterministic scan first, every business rule numbered and sourced, behavior frozen in characterization tests *before* any rewrite, then slice-by-slice replacement behind flags — with machine-checked gates between phases and a zero-tolerance equivalence proof before cutover.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-yellow.svg)](#)
[![Tests](https://img.shields.io/badge/tests-93%20passing-brightgreen.svg)](#)
[![Agents](https://img.shields.io/badge/Claude%20Code%20·%20OpenCode%20·%20Cursor%20·%20Cline%20·%20Windsurf-supported-informational.svg)](#install)

[Quickstart](#-quickstart) · [Why](#-why-this-exists) · [Workflow](#-how-it-works) · [Worked example](examples/order-pricing-legacy/) · [Playbooks](playbooks/) · [Français](README.fr.md)

</div>

---

## ⚡ Quickstart

```bash
# 1. Scan any legacy tree — stdlib only, secrets redacted by location
python3 scripts/legacy-scan.py --root path/to/legacy --out reports --format both

# 2. Install for your agent (one per host, detailed guides in install/)
git clone https://github.com/flemag/legacy-modernization-skill.git ~/.claude/skills/legacy-modernizer
# OpenCode:  ~/.config/opencode/skill/legacy-modernizer/
# Cursor/Cline/Windsurf: copy AGENTS.md into your project

# 3. Ask the agent to modernize — it starts at Phase 0 intake, not at rewriting
```

Then the agent works through six gated phases. It cannot skip a gate: `scripts/check-gates.py` exits non-zero until the evidence exists.

## 🎯 Why this exists

An AI agent handed legacy code fails in three predictable ways:

1. **It rewrites too fast**, before understanding the real data flow.
2. **It "fixes" historical business rules** it mistakes for bugs — specific rounding, customer exceptions, Tuesday discounts in department 59.
3. **It breaks compatibility** (dates, encodings, schemas) because no reference tests exist.

`legacy-modernizer` converts each failure into a stop rule (R1–R7) enforced by executable gates, not by prompting hope.

**What makes it different**

- **Gates are code, not prose.** `check-gates.py` refuses phase transitions without artifacts, owners, fixtures and green tests.
- **Behavior is proven before it is touched.** Golden-master characterization (Michael Feathers) + differential testing + shadow runs.
- **Quirks have owners.** Strange behavior goes in a signed Quirk Ledger — preserved and tested until a human decides, never silently "cleaned up".
- **Every rule is traceable.** `BR-001…BR-N` in business language, each citing `file:line`, each covered by a named test.
- **Context is budgeted.** A deterministic scan maps hotspots first, so the skill works on monoliths without flooding the agent's window.
- **The skill tests itself.** Six behavioral eval scenarios (read-only discipline, quirk preservation, gate refusal, secret hygiene…) with a publish threshold in [`evals/`](evals/).

## 🔁 How it works

```mermaid
flowchart LR
  P0[Phase 0<br/>Intake] --> P1[Phase 1<br/>Archaeology<br/>read-only]
  P1 --> P2[Phase 2<br/>Business rules<br/>BR-xxx + quirks]
  P2 --> P3[Phase 3<br/>Characterization<br/>golden master]
  P3 --> P4[Phase 4<br/>Strangler lots<br/>flags + rollback]
  P4 --> P5[Phase 5<br/>Proof<br/>differential + shadow]
```

| Phase | Deliverable | Gate |
| --- | --- | --- |
| 0 Intake | `INTAKE-BRIEF.md` | boundary, owners, target stack named |
| 1 Archaeology | `ARCHAEOLOGY-REPORT.md` + scan | read-only, hotspots, `file:line` proof |
| 2 Rule mining | `BUSINESS-RULES-CATALOG.md`, `QUIRK-LEDGER.md` | every rule sourced and owned |
| 3 Characterization | fixtures, plan | 100% green on legacy code |
| 4 Cutting | `MIGRATION-ROADMAP.md`, ADRs | every lot: flag, rollback, parity |
| 5 Implementation | modern code, shadow report | 0 unaccepted mismatches |

Stop rules R1–R7 are defined in [SKILL.md](SKILL.md) and enforced by [`scripts/check-gates.py`](scripts/check-gates.py).

## ⚖️ Before / After

| Without this skill | With legacy-modernizer |
| --- | --- |
| Agent rewrites from a skim of a few files | Deterministic scan first; hotspots drive reading |
| Strange behavior "cleaned up" silently | Quirks ledgered, owned, preserved until decided |
| No idea what the old code computed | `BR-001`…`BR-N` catalog with `file:line` sources |
| New code, new bugs, no reference | Golden-master fixtures recorded from the legacy code itself |
| Big Bang cutover weekend | Vertical lots behind flags, drilled rollback |
| "Trust me, it works" | Differential + shadow proof: 0 unaccepted mismatches |

## 📦 Worked example

[`examples/order-pricing-legacy/`](examples/order-pricing-legacy/) is a complete, reproducible case: a legacy pricing script with deliberate traps (weekday discounts, Corsica shipping, credit-note VAT, a Belgian VAT override, pre-rounding of unit prices), the scan and audit it generates, twelve golden fixtures, a modern `Decimal`-based replacement, and a shadow report proving **cent-exact parity at zero tolerance**.

## 🧭 Playbooks

Stack-specific migration guides in [`playbooks/`](playbooks/), each with a validated schema (frontmatter + fixed sections, checked by [`scripts/validate-skill.py`](scripts/validate-skill.py)):

- PHP spaghetti → modern API
- VBA/Excel macros → web app
- jQuery monolith → reactive UI
- Java EE / .NET Framework → clean architecture
- Stored procedures → application layer

## 🤖 Compatibility

| Host | Entry point | Guide |
| --- | --- | --- |
| Claude Code | Skill (`SKILL.md`) | [`install/claude-code.md`](install/claude-code.md) |
| OpenCode | Skill (`SKILL.md`) | [`install/opencode.md`](install/opencode.md) |
| Cursor | Project rule from `AGENTS.md` | [`install/cursor.md`](install/cursor.md) |
| Cline | `AGENTS.md` at project root | [`install/cline.md`](install/cline.md) |
| Windsurf | `.windsurfrules` from `AGENTS.md` | [`install/windsurf.md`](install/windsurf.md) |

## 🗂️ Repository layout

- [`SKILL.md`](SKILL.md) — the workflow brain (164 lines, progressive disclosure)
- [`references/`](references/) — methodology loaded on demand, budgeted per phase
- [`templates/`](templates/) — the gated deliverables
- [`scripts/`](scripts/) — `legacy-scan.py`, `excel-scan.py`, `check-gates.py`, `diff-behavior.py`, `validate-skill.py` (Python standard library only)
- [`examples/`](examples/) — the worked before/after proof
- [`evals/`](evals/) — behavioral evaluation suite
- [`playbooks/`](playbooks/) — stack migration guides

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the playbook schema, example requirements and commit rules. New playbooks (COBOL, Perl, AngularJS, Delphi…) and real-world case studies are especially welcome.

## 📄 License

MIT — see [LICENSE](LICENSE).
