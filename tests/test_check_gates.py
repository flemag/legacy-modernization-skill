"""Tests for scripts/check-gates.py."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_gates():
    spec = importlib.util.spec_from_file_location(
        "check_gates", ROOT / "scripts" / "check-gates.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_gates"] = module
    spec.loader.exec_module(module)
    return module


gates = load_gates()

INTAKE = """# Intake Brief

## System Boundary
Order pricing script.

## Service Continuity
No downtime during business hours.

## Target Stack
Python 3, standard library.

## Domain Owners
Pricing team.

## Secrets Policy
No secret in any deliverable.

## Success Criteria
Iso-functional output on fixtures.
"""

ARCHAEOLOGY = """# Archaeology Report

## Scope
pricing.py

## Entry Points
stdin

## Data Lifecycle
stdin -> compute -> stdout

## Dependency Map
stdlib only

## Dangerous Couplings
module-level CONFIG

## Dead Code
legacy_apply_old_discount

## Hotspots
pricing.py

## Mermaid Flow
```mermaid
flowchart TD
  A[stdin] --> B[compute]
```

## Open Questions
None.
"""

CATALOG = """# Business Rules Catalog

## How to Use
One row per rule.

## Rules
| ID | Rule | Source | Owner | Tests |
| --- | --- | --- | --- | --- |
| BR-001 | Tuesday discount | pricing.py:12 | Pricing team | test_br_001 |
| BR-002 | Banker rounding | pricing.py:40 | Pricing team | test_br_002 |

## Traceability
Fixtures cover both rules.
"""

QUIRKS = """# Quirk Ledger

## How to Use
One row per quirk.

## Ledger
| ID | Source | Observed | Hypothesis | Owner | Evidence | Status | Expires | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QUIRK-001 | pricing.py:80 | credit note | business rule | Pricing team | fixture | confirmed-business-rule | 2027-01 | preserve |

## Decisions
Preserve until confirmed.
"""


class TempRepo:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def write(self, relpath, content):
        path = self.root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def cleanup(self):
        self._tmp.cleanup()


class TestGates(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def test_missing_file_fails(self):
        result = gates.evaluate_gate(0, self.repo.root)
        self.assertEqual(result.status, "failed")
        self.assertTrue(any("INTAKE-BRIEF.md" in reason for reason in result.reasons))

    def test_empty_file_fails(self):
        self.repo.write("INTAKE-BRIEF.md", "")
        result = gates.evaluate_gate(0, self.repo.root)
        self.assertEqual(result.status, "failed")

    def test_placeholder_fails(self):
        self.repo.write("INTAKE-BRIEF.md", INTAKE.replace("Pricing team.", "<owner>"))
        result = gates.evaluate_gate(0, self.repo.root)
        self.assertEqual(result.status, "failed")
        self.assertTrue(any("placeholder" in reason for reason in result.reasons))

    def test_valid_g0_passes(self):
        self.repo.write("INTAKE-BRIEF.md", INTAKE)
        self.assertEqual(gates.evaluate_gate(0, self.repo.root).status, "passed")

    def test_valid_g1_passes(self):
        self.repo.write("ARCHAEOLOGY-REPORT.md", ARCHAEOLOGY)
        self.repo.write("legacy-scan.json", '{"schema_version": 1}')
        self.assertEqual(gates.evaluate_gate(1, self.repo.root).status, "passed")

    def test_g2_quirk_without_owner_fails(self):
        self.repo.write("BUSINESS-RULES-CATALOG.md", CATALOG)
        self.repo.write("QUIRK-LEDGER.md", QUIRKS.replace("Pricing team", ""))
        result = gates.evaluate_gate(2, self.repo.root)
        self.assertEqual(result.status, "failed")

    def test_g2_valid_passes(self):
        self.repo.write("BUSINESS-RULES-CATALOG.md", CATALOG)
        self.repo.write("QUIRK-LEDGER.md", QUIRKS)
        self.assertEqual(gates.evaluate_gate(2, self.repo.root).status, "passed")

    def test_parse_business_rules(self):
        rules = gates.parse_business_rules(CATALOG)
        self.assertEqual([rule["id"] for rule in rules], ["BR-001", "BR-002"])
        self.assertEqual(rules[0]["source"], "pricing.py:12")

    def test_parse_quirks(self):
        quirks = gates.parse_quirks(QUIRKS)
        self.assertEqual(quirks[0]["status"], "confirmed-business-rule")
        self.assertEqual(quirks[0]["owner"], "Pricing team")

    def test_gate_lookup_finds_generated_audit(self):
        self.repo.write("02-generated-audit/INTAKE-BRIEF.md", INTAKE)
        self.assertEqual(gates.evaluate_gate(0, self.repo.root).status, "passed")


class TestExtendedGates(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.repo.write("CHARACTERIZATION-PLAN.md", """# Characterization Plan

## Harness
Run the legacy CLI.

## Datasets
Twelve fixtures.

## BR Coverage
All eight rules covered.

## Non-testable Behavior
None.

## Gate G3 Evidence
legacy_tests_passed: 100
""")
        self.repo.write("03-fixtures/cases/case-01.json", '{"id": "case-01"}')
        self.repo.write("MIGRATION-ROADMAP.md", """# Migration Roadmap

## Lots
| ID | Scope | BR | Flag | Rollback | Parity |
| --- | --- | --- | --- | --- | --- |
| LOT-01 | pricing core | BR-001 | pricing-v2 | route to legacy | 12/12 fixtures |

## Parity Criteria
All fixtures match.

## Rollback
Delete the flag.

## Schedule
One week.
""")

    def tearDown(self):
        self.repo.cleanup()

    def test_g3_passes(self):
        self.assertEqual(gates.evaluate_gate(3, self.repo.root).status, "passed")

    def test_g3_requires_full_test_pass(self):
        plan_path = self.repo.root / "CHARACTERIZATION-PLAN.md"
        plan_path.write_text(
            plan_path.read_text().replace("legacy_tests_passed: 100", "legacy_tests_passed: 80")
        )
        self.assertEqual(gates.evaluate_gate(3, self.repo.root).status, "failed")

    def test_g4_lot_missing_rollback_fails(self):
        roadmap = self.repo.root / "MIGRATION-ROADMAP.md"
        roadmap.write_text(roadmap.read_text().replace("route to legacy", ""))
        self.assertEqual(gates.evaluate_gate(4, self.repo.root).status, "failed")

    def test_g4_passes(self):
        self.assertEqual(gates.evaluate_gate(4, self.repo.root).status, "passed")

    def test_g5_unaccepted_mismatch_fails(self):
        self.repo.write(
            "03-fixtures/diff-report.json",
            json.dumps({"unaccepted_mismatches": 1, "accepted_mismatches": 0, "cases": []}),
        )
        self.repo.write("04-modernized-output/pricing.py", "x = 1\n")
        self.repo.write("05-shadow-report/SHADOW-REPORT.md", "# Report\n\nAll good.\n")
        self.assertEqual(gates.evaluate_gate(5, self.repo.root).status, "failed")

    def test_g5_accepted_mismatch_passes(self):
        self.repo.write(
            "03-fixtures/diff-report.json",
            json.dumps({"unaccepted_mismatches": 0, "accepted_mismatches": 2, "cases": []}),
        )
        self.repo.write("04-modernized-output/pricing.py", "x = 1\n")
        self.repo.write("05-shadow-report/SHADOW-REPORT.md", "# Report\n\nAll good.\n")
        self.assertEqual(gates.evaluate_gate(5, self.repo.root).status, "passed")

    def test_g5_unknown_quirk_removal_fails(self):
        self.repo.write(
            "03-fixtures/diff-report.json",
            json.dumps({"unaccepted_mismatches": 0, "accepted_mismatches": 0, "cases": []}),
        )
        self.repo.write("04-modernized-output/pricing.py", "x = 1\n")
        self.repo.write("05-shadow-report/SHADOW-REPORT.md", "# Report\n\nAll good.\n")
        self.repo.write(
            "02-generated-audit/QUIRK-LEDGER.md",
            QUIRKS.replace("confirmed-business-rule", "unknown").replace(
                "preserve", "remove"
            ),
        )
        self.assertEqual(gates.evaluate_gate(5, self.repo.root).status, "failed")

    def test_load_state_defaults(self):
        state = gates.load_state(self.repo.root / "migration-state.json")
        self.assertEqual(state["phase"], 0)
        self.assertEqual(state["gates"], {})

    def test_cli_exit_codes(self):
        self.assertEqual(gates.main(["--root", str(self.repo.root), "--phase", "3"]), 0)
        self.assertEqual(gates.main(["--root", str(self.repo.root), "--phase", "0"]), 1)

    def test_cli_json_output(self):
        import io
        from contextlib import redirect_stdout

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            gates.main(["--root", str(self.repo.root), "--phase", "3", "--json"])
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["name"], "G3")
        self.assertEqual(payload["status"], "passed")

    def test_cli_bad_args_exit_2(self):
        with self.assertRaises(SystemExit) as caught:
            gates.main(["--nope"])
        self.assertEqual(caught.exception.code, 2)


class TestReadonly(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def _git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.repo.root)] + list(args),
            capture_output=True,
            text=True,
        )

    def test_readonly_detects_app_change(self):
        self.repo.write("a.py", "x = 1\n")
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
        self.repo.write("a.py", "x = 2\n")
        violations = gates.check_readonly(self.repo.root)
        self.assertIn("a.py", violations)

    def test_readonly_ignores_reports(self):
        self.repo.write("a.py", "x = 1\n")
        self._git("init", "-q")
        self._git("add", "-A")
        self._git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
        self.repo.write("reports/out.json", "{}")
        self.repo.write("migration-state.json", "{}")
        self.assertEqual(gates.check_readonly(self.repo.root), [])


class TestGateHardening(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def test_g2_placeholder_owner_fails(self):
        self.repo.write("BUSINESS-RULES-CATALOG.md", CATALOG.replace("Pricing team", "-"))
        self.repo.write("QUIRK-LEDGER.md", QUIRKS)
        self.assertEqual(gates.evaluate_gate(2, self.repo.root).status, "failed")

    def test_g2_source_without_location_fails(self):
        self.repo.write(
            "BUSINESS-RULES-CATALOG.md", CATALOG.replace("pricing.py:12", "nowhere")
        )
        self.repo.write("QUIRK-LEDGER.md", QUIRKS)
        self.assertEqual(gates.evaluate_gate(2, self.repo.root).status, "failed")

    def test_g0_html_tag_is_not_placeholder(self):
        self.repo.write("INTAKE-BRIEF.md", INTAKE + "\n<br>\n")
        self.assertEqual(gates.evaluate_gate(0, self.repo.root).status, "passed")

    def test_readonly_flags_app_reports_dir(self):
        self.repo.write("a.py", "x = 1\n")
        subprocess.run(["git", "-C", str(self.repo.root), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(self.repo.root), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(self.repo.root), "-c", "user.name=t", "-c",
             "user.email=t@t", "commit", "-qm", "init"],
            check=True,
        )
        self.repo.write("src/reports/app.py", "y = 2\n")
        violations = gates.check_readonly(self.repo.root)
        self.assertTrue(any(v.startswith("src") for v in violations))


class TestSheetNotation(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def test_g2_sheet_cell_source_passes(self):
        catalog = CATALOG.replace("pricing.py:12", "2024!Z37").replace("pricing.py:40", "2024!F6")
        self.repo.write("BUSINESS-RULES-CATALOG.md", catalog)
        self.repo.write("QUIRK-LEDGER.md", QUIRKS)
        self.assertEqual(gates.evaluate_gate(2, self.repo.root).status, "passed")

    def test_readonly_ignores_outside_root_files(self):
        self.repo.write("a.py", "x = 1\n")
        sub = self.repo.root / "sub"
        sub.mkdir()
        outer = self.repo.root
        subprocess.run(["git", "-C", str(outer), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(outer), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(outer), "-c", "user.name=t", "-c",
             "user.email=t@t", "commit", "-qm", "init"],
            check=True,
        )
        (outer / "outside.py").write_text("y = 2\n", encoding="utf-8")
        violations = gates.check_readonly(sub)
        self.assertFalse(any("outside.py" in v for v in violations))


if __name__ == "__main__":
    unittest.main()
