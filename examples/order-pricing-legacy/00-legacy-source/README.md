# Legacy source — order pricing

`pricing.py` is a reconstruction of a production legacy script, kept deliberately faithful to the genre: procedural code, module-level mutable configuration, a hardcoded (fictional) API key, a dead helper, a bare `except`, float-facing money helpers, and historical artefacts documented in comments.

Business behaviours embedded on purpose (sources are `pricing.py` line numbers):

- Tuesday + department 59 weekday discount.
- Free shipping above 500.00, Corsica always billed 15.00.
- Single VAT rate chosen by the dominant line; Belgian hardware override.
- Credit lines (negative quantity) negate amount and VAT.
- Loyalty cap above 100000.00.
- Unit price rounded before multiplication.
- Half-even rounding to cents through the decimal string form.

Do not "fix" this file. It is the golden master the modernized output must match.
