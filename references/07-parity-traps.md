# Parity Traps

Equivalence can be broken by inputs your tests never generate. This file lists the classic traps; check every one before claiming parity.

## Encodings

- Latin-1/cp1252 bytes rendered as UTF-8 mojibake (`cafÃ©`).
- BOM present in legacy exports, absent in modern ones.
- Normalization: composed vs decomposed accents compare unequal byte-wise.

Guard: fixtures include accented and non-Latin names; compare decoded strings, not bytes.

## Time Zones

- Legacy stores local naive datetimes; modern stores UTC. DST transitions shift by one hour twice a year.
- Weekday rules ("Tuesday discount") depend on the store's local date, not UTC date.

Guard: pin the reference timezone in fixtures; test a DST transition weekend.

## Decimals and Rounding

- Binary floats: `0.1 + 0.2 != 0.3`. Legacy float totals rounded at display hide real drift.
- Half-up vs half-even (banker's) rounding differ exactly on `.xx5` values.
- Unit price rounded before multiplication (legacy artefact) vs total rounded after.

Guard: money as `Decimal`, fixtures at every `.xx5` boundary, rounding mode recorded per rule.

## NULL Semantics

- SQL `NULL` vs empty string vs `0` vs missing key: four different legacy behaviors.
- JSON `null`, absent field, and `""` must not be conflated in the modern schema.

Guard: fixtures with null, missing, empty, and zero variants of each money/string field.

## Collation and Sorting

- Case-insensitive or accent-insensitive collation changes ordering and matching (`Muller` = `Müller` in a German collation).
- Locale decimal separator (`,` vs `.`) in exports.

Guard: ordering fixtures under the legacy collation; explicit locale in every parse.

## Locale Formats

- Date formats `31/12/2024` vs `2024-12-31` silently swapped day/month.
- Thousands separators and currency symbols in CSV exports.

Guard: ISO dates in fixtures; locale declared, never inferred from the host.

## Silent Truncation

- Fixed-width fields truncate names and references without error.
- Integer overflow in legacy `int` columns when volumes grow.

Guard: boundary fixtures at field width and at 2^31.

## Trigger Ordering

- Database triggers fire in creation order; application code mimicking them must preserve effect order.
- Defaults and `ON UPDATE` side effects invisible to code reading.

Guard: the archaeology report lists triggers; differential fixtures exercise each side effect.

## Checklist

- [ ] Encoding, timezone, rounding, NULL, collation, locale reviewed per slice.
- [ ] Fixtures cover DST, `.xx5` rounding, accented text, null vs missing.
- [ ] Any tolerated difference is listed in the parity criteria with a bound.

## Worked Micro-Example

Legacy rounds unit price to 2 decimals before multiplying by quantity; modern code rounds the line total. For `unit_price = 10.005`, `quantity = 3`:

- Legacy: `round(10.005) = 10.00` (half-even at binary float 10.004999...) x 3 = 30.00.
- Modern naive: `10.005 x 3 = 30.015` -> rounds to 30.02.

Both look reasonable; only one matches the ledger. The fixture pins the legacy result, and the rule (`BR-008`) records the artefact as intentional parity, not as a bug to fix silently.

## Final Sweep

Before gate G5, run the trap list against the diff report:

- Any accepted divergence must name its trap category.
- Numeric tolerance must be justified per field, never global by default.
- Date fixtures must include one DST transition and one leap day.

## Quick Reference Table

| Trap | Symptom | First fixture to write |
| --- | --- | --- |
| Encoding | Mojibake in names | Accented customer name |
| Time zone | One-hour drift twice a year | DST transition date |
| Rounding | One-cent total differences | `.xx5` unit price |
| NULL | Missing vs empty confusion | Null, missing, empty, zero |
| Collation | Wrong sort order | Names differing only by accent/case |
| Locale date | Day/month swapped | `01/02/2024` style legacy date |
| Truncation | Clipped references | Maximum-width string |
| Trigger order | Side effect missing | Entity with update trigger |
