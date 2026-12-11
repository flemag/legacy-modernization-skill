---
stack: stored-procedures
source: [sql]
target: [application-layer]
difficulty: high
risk: high
verified_on: "2026-12"
related_references: ["03", "07"]
tools: [sqlfluff, tsqlt]
---

# Stored Procedures to Application Layer

## Typical Symptoms
- Thousands of lines of PL/SQL or T-SQL holding pricing, allocation and workflow rules.
- Dynamic SQL built by concatenation, with `EXEC` of assembled strings.
- Cursors, temp tables and global temporary state threading logic through a session.
- Rules duplicated in triggers, defaults and check constraints.
- Clients calling procedures positionally; parameter meaning lives in call order.

## Fatal Migration Pitfalls
- **Transaction and locking semantics.** Procedure-local transactions, savepoints and isolation hints are behaviour. The application layer must reproduce or consciously upgrade them with tests for both.
- **Error-code contracts.** Clients branch on `SQLCODE`/error numbers and `RAISERROR` messages; renaming errors breaks callers silently.
- **Implicit conversions.** Concatenation coerces types (dates, numbers) per locale/session settings; moving logic to the app changes coercion points.
- **Trigger side effects.** Extraction that ignores triggers loses audits and cascades. Inventory every trigger touching migrated tables.
- **Determinism traps.** `GETDATE()`/`SYSDATE`, `RAND()`, unordered `TOP/FETCH` without `ORDER BY`: fixtures must pin or seed each one.

## Mapping Table
| Legacy pattern | Modern equivalent |
| --- | --- |
| Business rules inside procedures | Application service methods with unit tests |
| Cursor loops over rowsets | Set-based queries or streamed reads with pinned order |
| Dynamic SQL concatenation | Parameterized queries, allow-listed identifiers |
| Temp-table pipelines | Explicit staging tables or CTEs with lifetimes |
| **`RAISERROR` / `RAISE_APPLICATION_ERROR` codes** | Typed domain errors mapped to the legacy codes at the boundary |
| Trigger-maintained audit columns | Application-level audit writes, triggers kept during transition |
| Session `SET` options affecting semantics | Explicit settings captured at the boundary |

## Security and Performance Checklist
- Dynamic SQL injection surface inventoried; allow-list for identifiers, parameters for values.
- `EXECUTE AS` / definer-rights procedures audited before reimplementation.
- Row-level security and ownership chains preserved or replaced explicitly.
- Deadlocks: lock order in migrated flows characterized under concurrency fixtures.
- Execution plans: set-based rewrites compared before cutover; N-by-cursor loops flagged with cardinality fixtures.
- Secrets in `DBMS`/`xp_` calls rotated, never migrated.

## Automated Tools
- sqlfluff: dialect lint and layout; formatting commits separate from logic.
- tSQLt (SQL Server) / pgTAP (PostgreSQL): unit tests for procedures before extraction.
- Dependency extraction: `sys.sql_expression_dependencies` / `pg_depend` inventories call graphs.
- Fixture replay: call procedures with recorded parameters, diff result sets in the harness.

## Definition of Done
- Procedure and trigger inventory complete with call graphs.
- Every extracted rule has a `BR-xxx` and a result-set fixture.
- Error-code contract preserved at the boundary or explicitly versioned.
- Differential result-set comparison: zero unaccepted mismatches.
- Rollback: procedures remain deployed (disabled at the facade) until the observation window closes.

## Field Notes

- Linked-server calls and `OPENROWSET` reads are external dependencies; map them in Phase 1.
- `OUTPUT` parameters and return codes are contracts; client code branches on both.
- Database defaults on migrated columns must be reimplemented or kept deliberately.
- Identity/sequence gaps under rollback differ per engine; pin the behaviour tested.
- `NOLOCK` reads in legacy code are a consistency decision, not an accident; record it.
- Long-running cursor jobs usually hide a batch schedule the app layer must own explicitly.
- Collation of every migrated text comparison belongs to reference 07.
- Test result sets with duplicates and NULLs, not only happy-path rows.
