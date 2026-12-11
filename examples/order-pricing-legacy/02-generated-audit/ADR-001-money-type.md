# ADR-001: Decimal money type replaces float arithmetic

## Context
The legacy script computes with floats and rounds through a decimal-string helper (`pricing.py:43`). Rewriting money as raw floats in modern code reintroduces one-cent drift on half-cent boundaries; rewriting with a third-party money library adds a dependency the skill forbids for its own tooling and complicates the example.

## Decision
Introduce a small `Money` value object in `pricing/money.py` wrapping `decimal.Decimal`, quantized to cents with ROUND_HALF_EVEN (BR-002). Construction from external floats goes through `Decimal(str(value))`, reproducing the legacy helper on cent-scale inputs while keeping subsequent arithmetic exact.

## Alternatives
| Option | Advantage | Cost | Rejected because |
| --- | --- | --- | --- |
| Keep floats, round at output | Smallest diff from legacy | Drift survives inside sums and discounts | Fails BR-002 on boundary values |
| Third-party money library | Rich API | New dependency, version risk | Standard library suffices for this surface |
| Integer cents | Exact everywhere | Rates and percentages need rescaling everywhere | Decimal expresses the legacy rates directly |

## Consequences
- Arithmetic stays standard-library only.
- BR-008 (unit price rounded before multiplication) is enforced at model construction, visible in one place.
- JSON output converts cent-quantized Decimals to float, which round-trips exactly at cent scale.

## Reversal
Replace `Money` internals with integer cents: the public API (`from_value`, operators, `to_float`) is the seam. Cost is one module plus its tests; no caller changes.
