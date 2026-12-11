# Automated Refactoring Tools

## Rule: Codemod Before Manual

Before rewriting by hand, check whether a codemod, linter autofix, or AST transform exists for the stack. Manual rewriting of mechanical changes is slow, unreviewable, and error-prone. Codemods are diffable and repeatable.

## PHP

- Rector: rule-based upgrades (`mysql_*` to PDO, PHPUnit namespaces, typed properties).
- PHPStan: levels up to max catch type errors before you move code.
- PHP-CS-Fixer: formatting only, commit separately from logic changes.

## Java and .NET

- OpenRewrite: recipes for Spring/Jakarta, JUnit 5, records, `var`, nullable annotations.
- ArchUnit: enforce the target layering in tests during migration.
- Roslyn analyzers: portable .NET Framework -> modern .NET warnings as errors.

## JavaScript and TypeScript

- jscodeshift: AST codemods for jQuery removal, CommonJS -> ESM, React class -> hooks.
- ts-morph: typed transforms when types must be preserved (`any` elimination).
- ESLint `--fix`: mechanical lint only; never mix with logic edits in one commit.

## Python

- libcst: concrete syntax tree transforms that preserve formatting.
- Ruff: lint, import sorting, pyupgrade rules for Python 2 -> 3 idioms.
- Bowler: targeted AST edits on large codebases.

## SQL

- sqlfluff: dialect lint and layout normalization.
- tSQLt / pgTAP: unit tests for stored procedures before extraction.
- Formatters per dialect keep diffs reviewable; behavior tests do the real proving.

## VBA

- Rubberduck: inspections for unused variables, missing `Option Explicit`, procedure metrics.
- Export modules to `.bas` text, version them, re-import after edits.
- Extract pure calculation procedures first; UI glue (cell writes, MsgBox) stays behind the facade longest.

## Verification Protocol

For every codemod run:

1. One codemod per commit.
2. Characterization tests green before and after.
3. Diff reviewed semantically, not skimmed.
4. `diff-behavior.py` run when behavior could change.

A codemod that changes behavior is a rewrite: it needs lots, flags and parity criteria like any other.

## Checklist

- [ ] Tool existence checked before manual rewrite.
- [ ] Version pinned in the roadmap.
- [ ] Tests green before and after the transform.
- [ ] Transforms committed separately from logic changes.

## Choosing a Tool

Criteria, in order:

1. Maintained (release within the last year) and documented.
2. Runs on the legacy version you actually have, not the latest.
3. Produces reviewable diffs, ideally one concern per run.
4. Has a dry-run or diff mode.
5. Fails loudly on unparseable files instead of skipping them silently.

## Risks

- Codemod silently changing semantics (name collision after import rewrite).
- Tool upgrading syntax but not idioms: valid modern code, same spaghetti.
- Mixed formatting diffs hiding the semantic diff: always format in a separate commit.

## Worked Micro-Example

Python 2 print statements: `lib2to3` is removed from modern Python; use Ruff's pyupgrade (`UP006`/`UP007` family) plus `future` imports removed by libcst transforms, then run characterization fixtures before and after. The transform commit contains only syntax; the idiom cleanup is a later lot.

## Recording Tool Use

In the ADR for the lot, record: tool name, version, rules or recipes enabled, files touched, test evidence before/after. A future maintainer must be able to reproduce the transform from that note alone.

## When Manual Is Correct

- The transform is business-rule-shaped, not syntax-shaped.
- The codemod cannot see the semantics (dynamic dispatch, macros, reflection).
- The file count is tiny and review cost of a tool run exceeds hand editing.

Those cases still need characterization tests first; "manual" never means "untested".

Tool output is a diff to review, never a result to trust.
