---
stack: vba-excel
source: [vba, excel-formulas]
target: [web-app]
difficulty: high
risk: high
verified_on: "2026-12"
related_references: ["02", "03", "07"]
tools: [rubberduck]
---

# VBA Excel to Web App

## Typical Symptoms
- Business logic split between cell formulas and VBA macros, undocumented either way.
- Volatile functions (`NOW()`, `RAND()`, `INDIRECT`, `OFFSET`) make outputs move.
- Named ranges used as a hidden API; print areas double as data ranges.
- `On Error Resume Next` everywhere; failures look like successes.
- External workbook links that break silently when files move.
- UserForms holding state that the web app must reproduce or drop explicitly.

## Fatal Migration Pitfalls
- **Trusting displayed values.** Excel displays rounded numbers; stored precision differs. Characterize stored values via export, not screenshots.
- **Hidden sheets and very-hidden states.** Logic lives there; inventory sheet visibility states in Phase 1.
- **Circular references with iterative calculation on.** Results converge slowly; the web app needs explicit fixed-point rules or iteration caps.
- **Array constants in formulas.** Hardcoded lookup tables inside formulas are business rules; translate them to catalog rows.
- **Date system (1900 vs 1904)** and the fictitious 1900-02-29: date arithmetic near that boundary differs between Excel and any real calendar.
- **Locale separators.** Comma-decimal locales change formula parsing on export.
- **Orphan totals with dead references.** A headline total can survive as `#REF!` after rows were deleted (observed: `SUM(AY487,#REF!)`); inventory cached errors before trusting any total.
- **Hardcoded anchors inside cumulative chains.** Running balances often mix typed constants (11, 11, 0) inside formula chains; the chain breaks silently at every manual reset. Map each anchor as a business-rule candidate.
- **Magic conversion factors in stray notes.** A per-day conversion (e.g. -7,4296) may be documented only in one far-away cell note; search all texts for numbers near formulas.
- **Dead counters for codes the validation never offers.** Whole counter blocks can test for a code (`"CET"`) that the entry list no longer contains; classify per block before migrating.
- **Template sheets inherit cached errors.** The "next year" copy sheet carries prior errors; treat it as a template to characterize, not as clean ground.

## Mapping Table
| Legacy pattern | Modern equivalent |
| --- | --- |
| Cell formula mesh | Pure calculation service with unit tests |
| `VLOOKUP` / `XLOOKUP` chains | Explicit lookup tables with key types |
| PivotTables | Group-by queries with pinned aggregation rules |
| Macros writing cells | Application service returning a document DTO |
| `MsgBox` validation | Structured validation errors per field |
| Hidden config sheets | Configuration table with owners |
| Emailing the workbook | Generated report artifact (PDF/CSV) |
| `NOW()` stamps | Injected clock input, recorded in fixtures |

## Security and Performance Checklist
- Macros carrying credentials or file paths: rotated, never migrated.
- Personal data in workbooks: inventory columns before designing the schema.
- Formula injection in exports (cells starting with `=`, `+`, `-`, `@`) sanitized by the web layer.
- Calculation performance: volatile chains replaced by deterministic recomputation.
- Concurrency: two editors on one workbook become optimistic locking in the web app.
- Audit: every computed total reproducible from inputs, unlike the workbook original.

## Automated Tools
- `scripts/excel-scan.py`: stdlib cartography of sheets, formulas (shared-formula aware), stored values, validations and cached errors for `.xlsx`/`.xlsm` when `legacy-scan.py` only sees a binary blob.
- Rubberduck: inspections for unused variables, missing `Option Explicit`, long procedures.
- Export modules to `.bas` text files so diffs and archaeology are possible at all.
- Formula extraction scripts that list every formula, its precedents and its volatile functions.
- CSV export of stored values as the golden-master source (reference 03).

## Definition of Done
- Formula inventory complete: every non-empty formula cell classified pure, volatile, or external.
- Golden exports captured from stored values, not displayed values.
- Each `BR-xxx` traces to cells or procedures by address.
- Differential run over workbook-derived fixtures: zero unaccepted mismatches.
- Date-system and locale decisions recorded as ADRs.

## Field Notes

- Inventory external links before anything else; dead links are silent zero-substitutions.
- Print settings occasionally encode business grouping; check them before deleting sheets.
- UserForm defaults are rules too; record initial values as fixtures.
- `Application.Volatile` calls mark hidden recalculation contracts.
- Locked and protected sheets often hide the real calculation ranges.
- Always export stored values; formatted display values lie by rounding.
