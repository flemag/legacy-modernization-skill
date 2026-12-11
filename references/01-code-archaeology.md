# Code Archaeology

Goal: prove what the system does today, without changing anything. Phase 1 is read-only.

## Scan First

Run the deterministic scan before reading a single source file:

```bash
python3 scripts/legacy-scan.py --root . --out reports --format both --top 20
```

The scan gives inventory, per-file branch counts, nesting, TODOs, redacted secret locations, the import graph, orphan candidates, likely entry points, git churn and a hotspot score (0.6 complexity + 0.4 churn). Read `reports/legacy-scan.md` fully. Read `reports/legacy-scan.json` when a number must be reused in a report.

## Entry Points

Enumerate every way execution starts. Do not trust filenames.

| Kind | Signals |
| --- | --- |
| HTTP route | framework decorators, `$_SERVER`, route tables |
| CLI / batch | `main`, `__name__ == "__main__"`, shebang, cron lines |
| Event / queue | consumers, listeners, triggers |
| Spreadsheet macro | `Workbook_Open`, button handlers, scheduled macros |
| Library entry | public exports used by other systems |

Record `file:line` for each entry point and its trigger.

## Data Lifecycle

Trace one representative flow per entry point. For every hop, answer: where does the value enter, where is it mutated, where is it stored, where does it leave?

```text
stdin/file/HTTP -> parse -> compute -> persist -> render/report
```

Watch for hidden mutation: globals, shared mutable config, in-place list edits, database defaults, triggers. A mutation you cannot see is a rule you will lose.

## Coupling Smells

| Smell | Why it is dangerous |
| --- | --- |
| Mutable global / singleton | Hidden state, order dependence |
| SQL inside the view | Business logic drowned in display code |
| Empty `catch` | Silent errors confused with success |
| Undocumented dependency | External service discovered in production |
| Coupling by file format | The format becomes an invisible contract |
| `eval`, `exec`, SQL concaténé | Injection et comportement non filtrable |

Cite each finding as `fichier:ligne`. A coupling without a location is an opinion.

## Dead Code

Candidates: zero inbound imports in the scan graph, functions never called, unreachable branches, files not deployed. Verify with text search before declaring death: dynamic dispatch, reflection, string-based handlers and cron references make "unused" code alive. Dead code is characterized like any other code until an owner signs its removal.

## Diagrams

One Mermaid flowchart per system, nodes labeled with component names, edges labeled with data. Keep it under twenty nodes; split by entry point instead of drawing everything.

## False Negatives

The scan misses: generated code, reflection, string-built queries, timezone and encoding behavior, database-side logic (triggers, stored procedures, defaults). List what the scan cannot see in the report's open questions. That list decides manual reading.

## Deliverable

`ARCHAEOLOGY-REPORT.md` from `templates/`, hotspots pasted from the scan, diagram included, zero application change.

## Worked Micro-Example

Legacy monolith `calc.py` (one file, stdin JSON in, JSON out):

- Scan: 1 file, 214 lines, 23 branches, hotspot score 1.0, entry point `python-main` at `calc.py:1`, one TODO, one redacted secret candidate.
- Entry points: stdin CLI only. No HTTP, no cron.
- Lifecycle: `parse_order` -> `compute_order` -> JSON stdout. Mutation hidden in module-level `CONFIG` dict.
- Smells: bare `except: pass` around date parsing (`calc.py:61`); dead function `legacy_apply_old_discount` with zero inbound edges.
- Open questions: database defaults invisible to the scan; Tuesday discount rationale unknown.

That is enough to pass G1 without having read all 214 lines: hotspots and entry points were read, the rest was sampled at decision points.

## Checklist

- [ ] Scan executed, JSON and Markdown produced.
- [ ] Every entry point listed with `file:line`.
- [ ] One lifecycle trace per entry point.
- [ ] Couplings cited, dead code verified by search.
- [ ] Diagram present, open questions listed.
- [ ] No application file modified (`git status` clean outside `reports/`).

## Sampling Rule

Reading everything is impossible on a monolith and unnecessary. Read: entry points, hotspots, one full lifecycle trace, and every decision point found by branch search. Sample the rest at function boundaries. State the sampling explicitly in the report so the owner knows what was not read.

Empty the scan output of secrets before quoting it anywhere: the scanner already redacts, humans must not reintroduce values from memory.
