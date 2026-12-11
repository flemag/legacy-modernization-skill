---
stack: php-spaghetti
source: [php]
target: [api]
difficulty: high
risk: high
verified_on: "2026-12"
related_references: ["03", "06", "07"]
tools: [rector, phpstan, php-cs-fixer]
---

# PHP Spaghetti to Modern API

## Typical Symptoms
- HTML, SQL and business logic in the same `.php` file, often hundreds of lines.
- `mysql_*` calls or string-concatenated queries instead of prepared statements.
- `$_SESSION`, `$_GET`, `$_POST` read deep inside functions and templates.
- `include` chains with side effects; a header partial that starts output.
- Error handling by `or die()` and `@` suppression.
- No types, no autoload discipline, one global connection object.

## Fatal Migration Pitfalls
- **Rewriting the SQL string shape.** Legacy escaping (`addslashes`) changes semantics when replaced naively by prepared statements with different collations. Characterize query results first (reference 07).
- **Session shape loss.** Templates read `$_SESSION['cart']` keys directly; renaming keys breaks every view at once.
- **Output-before-headers.** Any stray `echo` breaks redirects in the new stack. The facade must absorb legacy output.
- **Treating `mysql_fetch_assoc` nulls as bugs.** End-of-result null is a sentinel some loops rely on.
- **Money in floats.** The legacy float-plus-round pattern must be characterized, then replaced by a Decimal/int-cents type behind one seam.

## Mapping Table
| Legacy pattern | Modern equivalent |
| --- | --- |
| `mysql_query($sql)` with concatenation | PDO prepared statement with bound parameters |
| Page script mixing HTML and SQL | Controller -> service -> repository, thin template |
| `$_SESSION` ad-hoc keys | Typed session DTO with explicit keys |
| `include 'header.php'` side effects | Layout/template inheritance, no output during bootstrap |
| `or die(mysql_error())` | Exception with logging, generic user error |
| Manual `htmlspecialchars` scattered | Escaping in the view layer by default |
| Global `$conn` | Injected connection factory |
| `switch($_GET['action'])` routing | Router with named routes |

## Security and Performance Checklist
- SQL injection: every query parameterized; legacy string-built queries inventoried in Phase 1.
- XSS: output escaping centralized; reflected parameters characterized before change.
- CSRF: state-changing forms gain tokens in the modern layer, behind the facade first.
- Passwords: legacy hashes (md5/sha1) flagged; upgrade on next login, never bulk-rehash.
- Secrets: config leaves the codebase; the scan redacts locations, owners rotate values.
- Performance: N+1 queries hidden in loops get fixtures before optimization.
- Sessions: fixation risk reviewed; cookie flags set in the modern layer.

## Automated Tools
- Rector: `mysql_*` to PDO, PHPUnit and PHP version upgrades.
- PHPStan: raise levels progressively; type errors are migration debt, recorded per file.
- PHP-CS-Fixer: formatting only, in its own commits.
- Codemod first for mechanical renames; characterization fixtures before and after (reference 06).

## Definition of Done
- Characterization fixtures green on legacy at 100 percent (gate G3).
- Every parameterized query proven equivalent on fixture data.
- Session DTO covers every key the views read.
- Differential run: zero unaccepted mismatches (gate G5).
- Rollback flag exercised; legacy reachable until the observation window closes.

## Field Notes

- The facade pattern pays off fastest on templates that read session keys directly.
- Characterize the mailing and PDF side effects; they hide inside page scripts.
- Upload handling is its own lot: legacy `$_FILES` shapes rarely survive contact with a framework.
- CLI scripts under `cron/` are entry points too; inventory them in Phase 1.
- Legacy `utf8` connection charset settings are behaviour: pin them in fixtures (reference 07).
