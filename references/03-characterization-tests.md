# Characterization Tests

Principle (Michael Feathers): a characterization test pins down what the code does today, right or wrong. It is a safety net, not a specification.

## Golden Master

Capture current outputs for chosen inputs, then assert equality forever:

```python
def test_golden_master():
    expected = run_legacy({"amount": 100})
    assert characterize({"amount": 100}) == expected
```

Procedure:

1. Build the harness around the legacy entry point. Do not modify legacy logic.
2. Freeze inputs as JSON fixtures with stable IDs.
3. Record legacy outputs as `expected`.
4. Require 100% green on the legacy code (gate G3) before writing modern code.

## Harness Patterns

| System | Harness |
| --- | --- |
| CLI taking stdin | subprocess, feed JSON, read JSON |
| HTTP service | test client against the real router |
| Spreadsheet macro | export sheets to CSV, compare cell values |
| Stored procedure | call with parameters, compare result sets |
| Library function | direct import, in-process |

## Datasets

Cover per rule (`BR-xxx`): nominal, boundary, and hostile inputs.

- Boundaries: 0, negative, null, empty string, leap date, maxint overflow, 1-cent thresholds.
- Encoding: accented characters, emoji, mixed case.
- Dates: Tuesday vs other weekday, DST transition, month/year rollover.

## Seeding Clock and Randomness

Replace `now()` with the input date, seed every RNG, freeze iteration order. Non-determinism you cannot seed goes in the plan's non-testable section with its substitution strategy (stub, tolerance, recorded fixture).

## Differential Testing

Run legacy and modern on the same generated inputs and classify every divergence:

```bash
python3 scripts/diff-behavior.py --fixtures 03-fixtures/cases \
  --legacy-cmd "python3 legacy/cli.py" --new-cmd "python3 modern/cli.py" \
  --json-out reports/diff-report.json
```

Accept a divergence only by listing its case ID in an `--accept-diffs` file with a written reason. Gate G5 requires `unaccepted_mismatches: 0`.

## Property-Based Testing with Stdlib

Without Hypothesis, generate structured random inputs in the harness:

```python
import random
rng = random.Random(42)
for _ in range(500):
    case = {"amount": rng.randint(0, 200000), "day": rng.choice(["MON", "TUE"])}
    assert run_new(case) == run_legacy(case)
```

Fix the seed in the fixture so failures reproduce.

## Fixture Versioning

Fixtures are versioned with the code. Changing an expected output requires a quirk decision or a new `BR-xxx`; never edit an expectation to make the new code pass.

## Non-Deterministic Systems

Document each source (clock, randomness, network, filesystem order) and its treatment: fixed input, seed, stub, sort-before-compare, or numeric tolerance with a written bound.

## Worked Micro-Example

Pricing CLI with weekday-dependent discount. The harness fixes `created_at` in the input, so Tuesday behavior is testable without a clock stub:

```json
{"id": "tuesday-59", "input": {"created_at": "2024-01-02", "postal_code": "59000", "items": []}, "expected": {"discount": 30.0}}
```

2024-01-02 is a Tuesday. The legacy run records `30.0`; the modern run must reproduce it exactly. A second fixture with `postal_code` `75000` pins the negative case.

## Checklist

- [ ] Harness runs legacy code unmodified.
- [ ] One fixture per `BR-xxx`, plus boundaries.
- [ ] Clock and RNG are inputs or seeds.
- [ ] 100% green on legacy before Phase 4 (gate G3).
- [ ] Differential run configured for Phase 5.
