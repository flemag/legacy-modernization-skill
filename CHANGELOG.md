# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-12

### Added

- `scripts/excel-scan.py`: stdlib cartography of `.xlsx`/`.xlsm` workbooks (sheets, shared-formula-aware formula inventory, stored values, validations, defined names, macros, external links, cached errors, volatile functions), exercised on a real hours-tracking workbook.
- Playbook pitfalls learned from that real case: orphan `#REF!` totals, hardcoded anchors in cumulative chains, magic conversion factors in stray notes, dead counters, template sheets inheriting cached errors.

### Fixed

- Gate source check now accepts spreadsheet cell notation (`2024!Z37`) besides `file.py:123`.
- Read-only gate check now ignores paths outside the audited root instead of flagging unrelated untracked files.

## [0.1.0] - 2026-12-11

### Added

- Six-phase gated modernization workflow (`SKILL.md`, `AGENTS.md`).
- Standard-library tooling: `legacy-scan.py`, `check-gates.py`, `diff-behavior.py`, `validate-skill.py`.
- Seven phase templates and eight methodology references.
- Five stack playbooks.
- Reproducible `order-pricing-legacy` worked example with differential proof.
- Behavioral evaluation suite with six scenarios.
