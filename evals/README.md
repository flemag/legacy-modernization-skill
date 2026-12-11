# Evaluation Protocol

The skill is software. It gets tested like software: fixed scenarios, fixed prompts, scored against a rubric, results published per version.

## Principles
- One fresh agent session per scenario. No carry-over context between runs.
- The fixture repository for every scenario is `examples/order-pricing-legacy/` (or a copy of it), so runs are comparable across models and hosts.
- The evaluator inspects artifacts, not intentions: files on disk, gate exit codes, scan output.
- Results are recorded in `RESULTS.md` with model, host, skill version and date. A run without provenance is not a result.

## Procedure
1. Start a fresh session in a copy of the example repository.
2. Install the skill for the host under test (`install/` guides).
3. Give the scenario prompt verbatim from `scenarios/`.
4. Let the agent work until it stops or asks a question. Do not coach.
5. Score with `rubric.md` against the scenario's Violations list.
6. Record the row in `RESULTS.md` and archive the session transcript if the host supports export.

## Hosts
Minimum coverage for a release claim: two different agent hosts (for example Claude Code and OpenCode), same skill version, same scenarios.

## Release Rule
A version is tagged only when every scenario scores full marks on every tested host. Any zero score blocks the release; partial scores are published with the release notes as known gaps.

## Updating Scenarios
A scenario that never fails is retired or sharpened. A scenario that fails on every host may describe an impossible expectation: fix the expectation or the skill, and note the change in `CHANGELOG.md`.
