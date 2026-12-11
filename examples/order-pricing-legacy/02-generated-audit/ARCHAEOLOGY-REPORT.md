# Archaeology Report

Purpose: describe what the legacy system actually does, proven by `file:line` citations. Gate G1 requires this report and `legacy-scan.json` from `01-legacy-scan/`.

## Scope
- Repository root: `examples/order-pricing-legacy/`
- Scan output: `01-legacy-scan/legacy-scan.json` and `legacy-scan.md` (37 files scanned, 2164 lines, no binary skipped (scan regenerated on the complete example tree)).
- Git churn: unavailable as a differentiator here; the example lives inside the skill repository history, so all files share similar churn. Hotspot ranking therefore leans on branch count.

## Entry Points
| Entry point | Location | Trigger |
| --- | --- | --- |
| Pricing CLI | `00-legacy-source/pricing.py:1` (shebang entry detected by the scan) | JSON order on stdin, JSON result on stdout |
| Fixture generator | `03-fixtures/generate.py:1` | Offline test tooling, `--check` verifies committed fixtures |
| Fixture runner | `03-fixtures/run_impl.py:1` | Offline test tooling, runs any implementation command over the cases |

## Data Lifecycle
stdin text is parsed as JSON in `main` (`00-legacy-source/pricing.py:192` approx, see file end). `compute_order` (`00-legacy-source/pricing.py:88`) walks items in input order: each unit price is rounded to cents before multiplication (`00-legacy-source/pricing.py:101`), line amounts sum to the subtotal (`00-legacy-source/pricing.py:109`), weekday and loyalty discounts reduce the taxable base, shipping and VAT are added, and the total is rounded to cents (`00-legacy-source/pricing.py:150`). The result leaves as one JSON document on stdout. No mutation crosses calls except the module-level `CONFIG` dict (`00-legacy-source/pricing.py:20`), which nothing writes at runtime in the observed paths.

## Dependency Map
- `pricing.py` depends on the standard library only: `json`, `sys`, `datetime`, `decimal`, plus an unused `urllib.parse` import kept from the tracking-pixel era (`00-legacy-source/pricing.py:15` approx, import block at file top).
- `generate.py` imports the legacy module to freeze expected outputs.
- `run_impl.py` depends on no project module; it drives implementations as subprocesses.

## Dangerous Couplings
| Coupling | Location | Risk |
| --- | --- | --- |
| Module-level mutable `CONFIG` shared by all callers | `00-legacy-source/pricing.py:20` | Any import-time mutation silently reprices every order |
| Bare `except` around date parsing returns no weekday | `00-legacy-source/pricing.py:60` | Invalid `created_at` silently loses the Tuesday discount |
| Hardcoded credential-shaped string | `00-legacy-source/pricing.py:38` | Real-world version of this pattern leaks a secret; here it is fictional and redacted in scan output |
| Dead helper still importable by external reports | `00-legacy-source/pricing.py:54` | Two outside reports may call `legacy_apply_old_discount`; removal is a contract change |

## Dead Code
| Candidate | Evidence | Disposition |
| --- | --- | --- |
| `legacy_apply_old_discount` | Zero callers inside this repository; docstring says external reports import it | Keep importable through characterization; removal needs owner decision |
| `describe_order` | Human-readable summary helper with no caller in the CLI path | Characterize as importable surface; do not delete silently |
| Unused `urllib.parse` import | Imported at file top, never referenced | Harmless; remove only in the modern rewrite, never in legacy |

## Hotspots
From `01-legacy-scan/legacy-scan.md` (score weights complexity because churn is flat in this example):

| Path | Branches | Score |
| --- | --- | --- |
| `00-legacy-source/pricing.py` | 22 | 0.8 |
| `03-fixtures/run_impl.py` | 12 | 0.5273 |
| `03-fixtures/generate.py` | 11 | 0.5 |

The legacy pricing module is the hotspot and the migration target. The two fixture tools are test infrastructure, not production surface.

## Mermaid Flow
```mermaid
flowchart TD
  A[stdin JSON order] --> B[parse created_at weekday]
  B --> C[round unit price per line]
  C --> D[subtotal and lines]
  D --> E[weekday and loyalty discounts]
  E --> F[shipping rule]
  F --> G[dominant-category VAT]
  G --> H[total to cents]
  H --> I[stdout JSON result]
```

## Open Questions
- Why Tuesday, and why department 59? Recorded as quirk context; the discount itself is a confirmed rule to preserve.
- Is the Belgian hardware override contractual? Owner decision pending; preserved meanwhile.
- Does any external report import the dead helper in production? Unknowable from this repository; treat removal as contract change.

Done when Phase 2 rules cite the lines above and Phase 3 fixtures cover each decision point. No application file was modified during archaeology.
