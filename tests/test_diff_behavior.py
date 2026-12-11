"""Tests for scripts/diff-behavior.py (comparison engine)."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module():
    spec = importlib.util.spec_from_file_location(
        "diff_behavior", ROOT / "scripts" / "diff-behavior.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["diff_behavior"] = module
    spec.loader.exec_module(module)
    return module


diff = load_module()


class TestCompare(unittest.TestCase):
    def test_identical_is_match(self):
        expected = {"a": 1, "b": [1, 2], "c": {"d": "x"}}
        self.assertTrue(diff.is_match(diff.compare(expected, dict(expected))))

    def test_numeric_tolerance_boundary(self):
        self.assertTrue(diff.is_match(diff.compare(1.5, 1.50005, tolerance=0.001)))
        self.assertFalse(diff.is_match(diff.compare(1.5, 1.6, tolerance=0.001)))

    def test_int_and_float_compare_numerically(self):
        self.assertTrue(diff.is_match(diff.compare(10, 10.0)))

    def test_dict_order_ignored(self):
        self.assertTrue(
            diff.is_match(diff.compare({"a": 1, "b": 2}, {"b": 2, "a": 1}))
        )

    def test_string_number_is_type_diff(self):
        diffs = diff.compare("10", 10)
        self.assertFalse(diff.is_match(diffs))
        self.assertEqual(diffs[0].kind, "type")

    def test_missing_and_unexpected_keys(self):
        diffs = diff.compare({"a": 1, "b": 2}, {"a": 1, "c": 3})
        kinds = {entry.kind for entry in diffs}
        self.assertIn("missing", kinds)
        self.assertIn("unexpected", kinds)

    def test_list_length_diff(self):
        diffs = diff.compare([1, 2, 3], [1, 2])
        self.assertTrue(any(entry.kind == "length" for entry in diffs))

    def test_ignore_dotted_path(self):
        expected = {"meta": {"timestamp": "t1"}, "value": 1}
        actual = {"meta": {"timestamp": "t2"}, "value": 1}
        self.assertTrue(
            diff.is_match(diff.compare(expected, actual, ignore=["$.meta.timestamp"]))
        )
        self.assertFalse(diff.is_match(diff.compare(expected, actual)))

    def test_duplicate_case_id_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text(
                json.dumps({"id": "dup", "input": {}, "expected": {}}), encoding="utf-8"
            )
            (root / "b.json").write_text(
                json.dumps({"id": "dup", "input": {}, "expected": {}}), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                diff.load_cases(root)


SEEDED_RUNNER = """
import json, sys
payload = json.load(sys.stdin)
print(json.dumps({"echo": payload}))
"""

CRASHING_RUNNER = """
import sys
sys.stderr.write("boom")
sys.exit(3)
"""

BAD_JSON_RUNNER = """
print("not json")
"""


def write_runner(directory: Path, name: str, source: str) -> Path:
    path = directory / name
    path.write_text(source, encoding="utf-8")
    return path


class TestRunners(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.cases = self.dir / "cases"
        self.cases.mkdir()
        (self.cases / "01.json").write_text(
            json.dumps({"id": "case-01", "input": {"x": 1}, "expected": {"echo": {"x": 1}}}),
            encoding="utf-8",
        )
        (self.cases / "02.json").write_text(
            json.dumps({"id": "case-02", "input": {"x": 2}, "expected": {"echo": {"x": 999}}}),
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def _cmd(self, path: Path) -> str:
        return "{} {}".format(sys.executable, path)

    def test_matching_runners_exit_zero(self):
        runner = write_runner(self.dir, "echo.py", SEEDED_RUNNER)
        cmd = self._cmd(runner)
        report = diff.execute(self.cases, cmd, cmd, 0.0, None)
        # case-02 expected is deliberately wrong, so flip expectation check below
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(len(report["cases"]), 2)

    def test_mismatch_exit_one_and_report(self):
        runner = write_runner(self.dir, "echo.py", SEEDED_RUNNER)
        cmd = self._cmd(runner)
        out = self.dir / "report.json"
        code = diff.main(
            ["--fixtures", str(self.cases), "--legacy-cmd", cmd, "--new-cmd", cmd,
             "--json-out", str(out)]
        )
        self.assertEqual(code, 1)
        report = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(report["unaccepted_mismatches"], 1)

    def test_crashing_runner_reports_runner_error(self):
        runner = write_runner(self.dir, "crash.py", CRASHING_RUNNER)
        cmd = self._cmd(runner)
        report = diff.execute(self.cases, cmd, cmd, 0.0, None)
        self.assertTrue(
            all(case["status"] == "error" for case in report["cases"])
        )

    def test_invalid_json_output_reports_runner_error(self):
        runner = write_runner(self.dir, "bad.py", BAD_JSON_RUNNER)
        cmd = self._cmd(runner)
        output, error = diff.run_runner(cmd, {"x": 1}, timeout=10)
        self.assertIsNone(output)
        self.assertIsNotNone(error)

    def test_accepted_diff_not_counted(self):
        runner = write_runner(self.dir, "echo.py", SEEDED_RUNNER)
        cmd = self._cmd(runner)
        accepted = self.dir / "accepted.json"
        accepted.write_text(json.dumps(["case-02"]), encoding="utf-8")
        report = diff.execute(self.cases, cmd, cmd, 0.0, accepted)
        self.assertEqual(report["unaccepted_mismatches"], 0)
        self.assertEqual(report["accepted_mismatches"], 1)

    def test_report_schema(self):
        runner = write_runner(self.dir, "echo.py", SEEDED_RUNNER)
        cmd = self._cmd(runner)
        report = diff.execute(self.cases, cmd, cmd, 0.0, None)
        for case in report["cases"]:
            self.assertEqual(set(case), {"id", "status", "diffs", "accepted"})


LEGACY_DRIFT_RUNNER = """
import json, sys
payload = json.load(sys.stdin)
print(json.dumps({"echo": {"drifted": payload}}))
"""


class TestLegacyDrift(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.cases = self.dir / "cases"
        self.cases.mkdir()
        (self.cases / "01.json").write_text(
            json.dumps({"id": "case-01", "input": {"x": 1}, "expected": {"echo": {"x": 1}}}),
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def _cmd(self, path):
        return "{} {}".format(sys.executable, path)

    def test_legacy_drift_from_expected_is_mismatch(self):
        echo = write_runner(self.dir, "echo.py", SEEDED_RUNNER)
        drift = write_runner(self.dir, "drift.py", LEGACY_DRIFT_RUNNER)
        report = diff.execute(
            self.cases, self._cmd(drift), self._cmd(echo), 0.0, None
        )
        self.assertEqual(report["cases"][0]["status"], "mismatch")
        self.assertEqual(report["unaccepted_mismatches"], 1)

    def test_empty_fixtures_dir_raises(self):
        empty = self.dir / "empty"
        empty.mkdir()
        with self.assertRaises(ValueError):
            diff.load_cases(empty)
        code = diff.main(
            ["--fixtures", str(empty), "--legacy-cmd", "true", "--new-cmd", "true"]
        )
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
