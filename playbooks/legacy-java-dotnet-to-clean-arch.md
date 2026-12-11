---
stack: legacy-java-dotnet
source: [java, dotnet]
target: [clean-architecture]
difficulty: high
risk: high
verified_on: "2026-12"
related_references: ["04", "06"]
tools: [openrewrite, archunit]
---

# Legacy Java / .NET to Clean Architecture

## Typical Symptoms
- God classes of several thousand lines mixing transport, logic and persistence.
- Static singletons and service locators hiding every dependency.
- XML configuration (Spring, `web.config`) wiring behaviour invisibly.
- Transaction boundaries declared in config or annotations nobody can find.
- Anemic entities plus fat static helpers.
- Reflection-based dispatch (struts/actions, ASMX) invisible to call graphs.

## Fatal Migration Pitfalls
- **Static state in singletons.** characterization must reset or isolate it; tests that leak state pass locally and fail in parallel.
- **XML/DI wiring as behaviour.** Removing a bean changes behaviour with zero code diff; inventory configuration as code in Phase 1.
- **Transaction semantics.** Annotation-driven transactions roll back on runtime exceptions only (Java) or commit scopes; the modern stack must reproduce the boundary tests-first.
- **Reflection dispatch.** Entry points found by framework conventions, not by `main` tracing; the archaeology scan undercounts them.
- **Serialization formats.** .NET BinaryFormatter, Java serialization, DataContract orderings: consumers may depend on field order. Pin bytes in fixtures.

## Mapping Table
| Legacy pattern | Modern equivalent |
| --- | --- |
| God service class | Focused application services per use case |
| Static singleton / service locator | Constructor-injected dependencies |
| XML bean wiring | Explicit composition root in code |
| DAO with raw SQL everywhere | Repository behind a port, SQL inside adapters |
| Fat static helpers | Domain service or pure functions |
| Annotation transactions found late | Explicit unit-of-work boundary at the application service |
| Session bean state | Stateless services, state in storage |
| Reflection dispatch actions | Explicit router to handlers |

## Security and Performance Checklist
- Deserialization endpoints (Java/.NET native formats) treated as untrusted-input surface.
- Connection and transaction leaks in god classes measured before redesign.
- Authorization annotations inventoried; implied "any authenticated user" rules preserved or escalated.
- N+1 access patterns hidden behind lazy loading characterized with query-count fixtures.
- Static credentials in config files rotated at cutover, never migrated.
- Thread-safety of former singletons re-proven under the new concurrency model.

## Automated Tools
- OpenRewrite: Spring/Jakarta, JUnit 5, modern syntax recipes; one recipe per commit.
- ArchUnit: layering rules as tests, so the target architecture is enforced during migration.
- Roslyn analyzers for .NET: warnings-as-errors after each lot.
- Dependency graphs from bytecode/assemblies to find god classes objectively.

## Definition of Done
- Configuration inventory complete; every bean/section classified keep, replace, or delete with owner sign-off.
- Characterization covers transaction boundaries and serialization bytes.
- ArchUnit (or equivalent) layering tests green.
- Differential run zero unaccepted mismatches; rollback flag drilled.

## Field Notes

- Session-scoped beans replicate request state poorly; characterize their lifecycle first.
- Batch jobs disguised as servlets/handlers are entry points with their own schedules.
- Legacy ORM lazy-loading exceptions surface only on detached entities; fixture them.
- `web.config` transforms per environment are behaviour: inventory each transform.
- COM interop and P/Invoke edges belong in the archaeology dependency map.
- Serialization byte fixtures are cheap insurance; write them before the first lot.

One lot per architectural seam; never migrate the composition root and a domain lot together.
