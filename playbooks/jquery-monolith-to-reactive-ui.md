---
stack: jquery-monolith
source: [javascript, jquery]
target: [reactive-ui]
difficulty: medium
risk: medium
verified_on: "2026-12"
related_references: ["03", "06"]
tools: [jscodeshift, typescript]
---

# jQuery Monolith to Reactive UI

## Typical Symptoms
- Thousands of lines mutating the DOM directly by selector.
- Global event handlers and `$(document).on` delegations with implicit contracts.
- State smeared across DOM attributes, closure variables and hidden inputs.
- AJAX success callbacks that also render, validate and persist.
- Plugins pinning jQuery versions through `$.fn` extensions.

## Fatal Migration Pitfalls
- **Losing event ordering.** Delegated handlers fire in registration-collection order; reactive state updates reorder effects unless fixtures pin them.
- **Double-fire on re-render.** Legacy code bound once per page; component remounts bind again unless teardown is explicit.
- **Hidden inputs as state.** Forms carry state in the DOM; the modern store must import those values at cutover or lose them.
- **Selector-coupled tests.** Characterization at the network and storage boundary survives; selector tests rot instantly.
- **CSS untouched but markup changed.** Keep class names stable during the strangler; restyle in a later lot.

## Mapping Table
| Legacy pattern | Modern equivalent |
| --- | --- |
| `$('#list').append(rowHtml)` | State-driven list rendering from a store |
| `$(document).on('click', '.btn', fn)` | Component event handlers with explicit props |
| `$.ajax` callback chains | Async data functions returning typed results |
| Hidden input state | Store state initialized from the server payload |
| Plugin calls `$.fn.datepicker` | Component with the same markup contract |
| Global `window.App` namespace | Module-scoped store |
| String-built HTML injection | Escaped templating / JSX |
| `.data()` cache on elements | Normalized client cache keyed by id |

## Security and Performance Checklist
- XSS: every string-built HTML sink (`html()`, `.append(string)`) inventoried; modern rendering escapes by default.
- CSRF tokens: legacy meta-token reads replaced by a single bus.
- Third-party scripts: legacy script tags audited; anything essential pinned behind the facade.
- Performance: handlers that re-query the whole DOM inside loops replaced by keyed state.
- Listeners: every global listener gets a teardown path before remounting.
- Bundle: legacy page weight recorded; the modern bundle must not regress beyond the agreed budget.

## Automated Tools
- jscodeshift: `$.ajax` call-site inventory, CommonJS to ESM, arrow-function normalization.
- TypeScript incremental adoption: `checkJs` first, strict later; types expose the hidden contracts.
- ESLint autofix for mechanical rules only, in separate commits.
- Characterization at the API boundary: record request/response fixtures before touching rendering.

## Definition of Done
- Event inventory complete: every delegated handler mapped to a component handler or a deletion decision.
- API-boundary fixtures green before and after each lot.
- No string-built HTML sinks remain uninventoried.
- Rollback: legacy bundle servable behind the same flag until the observation window closes.
- Visual diff on the characterization pages shows zero unaccepted differences.

## Field Notes

- Inline `onclick` attributes are entry points; count them in Phase 1.
- `setInterval` pollers carry refresh semantics the store must reproduce or drop explicitly.
- Animation callbacks ordering (`.animate` completion) encodes workflow steps.
- Global AJAX error handlers define the legacy error UX; pin messages in fixtures.
- Legacy scripts loaded conditionally per page must be inventoried per route, not globally.
- Keep the legacy bundle reachable behind the flag until analytics confirm no traffic.

Measure selector-coupled code before and after; the count should only fall.
