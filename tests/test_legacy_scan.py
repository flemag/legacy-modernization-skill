"""Tests for scripts/legacy-scan.py."""

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_scan_module():
    spec = importlib.util.spec_from_file_location(
        "legacy_scan", ROOT / "scripts" / "legacy-scan.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scan = load_scan_module()

# Fictional key assembled from fragments so no scanner matches the source text.
FAKE_STRIPE_KEY = "sk_live_" + "51H8fAkLkdIwHu7ixFAKEKEY0000"


class TempRepo:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def write(self, relpath, content, encoding="utf-8"):
        path = self.root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding=encoding)
        return path

    def cleanup(self):
        self._tmp.cleanup()


class TestDiscovery(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.repo.write("a.py", "x = 1\ny = 2\nz = 3\n")
        self.repo.write("vendor/b.php", "<?php echo 1; ?>\n")
        self.repo.write(".git/c", "git internal\n")
        self.repo.write("img.png", b"\x89PNG\x00\x00binary")
        self.repo.write("notes.txt", "caf\xe9\n", encoding="cp1252")

    def tearDown(self):
        self.repo.cleanup()

    def test_skips_git_and_hidden(self):
        files = scan.discover_files(self.repo.root, [])
        names = {p.relative_to(self.repo.root).as_posix() for p in files}
        self.assertIn("a.py", names)
        self.assertNotIn(".git/c", names)

    def test_applies_exclude_glob(self):
        files = scan.discover_files(self.repo.root, ["vendor/**"])
        names = {p.relative_to(self.repo.root).as_posix() for p in files}
        self.assertIn("a.py", names)
        self.assertNotIn("vendor/b.php", names)

    def test_binary_file_is_skipped(self):
        path = self.repo.root / "img.png"
        text, encoding = scan.read_text(path)
        self.assertEqual(text, "")
        self.assertEqual(encoding, "binary")

    def test_latin1_file_is_decoded(self):
        path = self.repo.root / "notes.txt"
        text, encoding = scan.read_text(path)
        self.assertIn("caf\u00e9", text)
        self.assertIn(encoding, ("cp1252", "latin-1"))

    def test_inventory_counts(self):
        files = scan.discover_files(self.repo.root, ["vendor/**"])
        inventory = scan.build_inventory(files, self.repo.root)
        self.assertEqual(inventory["files"], 2)
        self.assertEqual(inventory["by_language"]["python"], 1)
        self.assertGreaterEqual(inventory["lines"], 4)
        self.assertGreater(inventory["bytes"], 0)


class TestFileMetrics(unittest.TestCase):
    def test_branch_count(self):
        lines = [
            "if a:",
            "    for x in y:",
            "        pass",
            "elif b:",
            "    while c:",
            "        break",
        ]
        self.assertEqual(scan.count_branches(lines, "python"), 4)

    def test_nesting_tabs(self):
        lines = ["def f():", "\tif x:", "\t\treturn 1", "", "    y = 2"]
        self.assertEqual(scan.max_nesting(lines), 2)

    def test_todo_kinds(self):
        text = "# TODO fix me\n# FIXME later\n# HACK here\n# XXX watch\n"
        found = scan.find_todos(text)
        self.assertEqual([item["kind"] for item in found], ["TODO", "FIXME", "HACK", "XXX"])
        self.assertEqual([item["line"] for item in found], [1, 2, 3, 4])

    def test_secret_value_never_leaks(self):
        text = 'API_KEY = "' + FAKE_STRIPE_KEY + '"'
        found = scan.find_secrets(text)
        self.assertEqual(found[0]["kind"], "stripe-live-key")
        self.assertEqual(found[0]["preview"], "[REDACTED:stripe-live-key]")
        self.assertNotIn("51H8fAkLkdIwHu7ixFAKEKEY0000", json.dumps(found))

    def test_private_key_block(self):
        text = "key = '''-----BEGIN RSA PRIVATE KEY-----\\nMIIE'''\n"
        found = scan.find_secrets(text)
        self.assertEqual(found[0]["kind"], "private-key-block")

    def test_scan_file_keys(self):
        repo = TempRepo()
        try:
            repo.write("m.py", "if a:\n    pass\n# TODO shorten\n")
            report = scan.scan_file(repo.root / "m.py", repo.root)
            self.assertEqual(report["path"], "m.py")
            self.assertEqual(report["language"], "python")
            self.assertEqual(report["branches"], 1)
            self.assertEqual(report["todos"][0]["kind"], "TODO")
            self.assertEqual(report["secrets"], [])
        finally:
            repo.cleanup()


class TestImportGraph(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.repo.write("a.py", "import b\n")
        self.repo.write("b.py", "x = 1\n")
        self.repo.write("dead.py", "print('never imported')\n")
        self.repo.write("main.py", "if __name__ == '__main__':\n    pass\n")
        self.repo.write("pkg/__init__.py", "")
        self.repo.write("pkg/a.py", "from .b import x\n")
        self.repo.write("pkg/b.py", "x = 1\n")
        self.repo.write("broken.py", "import missing_module_xyz\n")
        self.repo.write("cyc1.py", "import cyc2\n")
        self.repo.write("cyc2.py", "import cyc1\n")

    def tearDown(self):
        self.repo.cleanup()

    def test_python_import_edge(self):
        files = scan.discover_files(self.repo.root, [])
        graph = scan.build_import_graph(files, self.repo.root)
        self.assertIn({"from": "a.py", "to": "b.py"}, graph["edges"])

    def test_relative_import_resolves(self):
        files = scan.discover_files(self.repo.root, [])
        graph = scan.build_import_graph(files, self.repo.root)
        self.assertIn({"from": "pkg/a.py", "to": "pkg/b.py"}, graph["edges"])

    def test_orphan_detected(self):
        files = scan.discover_files(self.repo.root, [])
        graph = scan.build_import_graph(files, self.repo.root)
        orphans = scan.find_orphans(graph, files, self.repo.root)
        self.assertIn("dead.py", orphans)
        self.assertNotIn("b.py", orphans)

    def test_entry_point_not_orphan(self):
        files = scan.discover_files(self.repo.root, [])
        entries = scan.detect_entry_points(files, self.repo.root)
        kinds = {entry["path"]: entry["kind"] for entry in entries}
        self.assertEqual(kinds.get("main.py"), "python-main")

    def test_unresolved_import_recorded(self):
        files = scan.discover_files(self.repo.root, [])
        graph = scan.build_import_graph(files, self.repo.root)
        self.assertIn("missing_module_xyz", graph["unresolved"])

    def test_import_cycle_does_not_recurse(self):
        files = scan.discover_files(self.repo.root, [])
        graph = scan.build_import_graph(files, self.repo.root)
        self.assertIn({"from": "cyc1.py", "to": "cyc2.py"}, graph["edges"])
        self.assertIn({"from": "cyc2.py", "to": "cyc1.py"}, graph["edges"])


class TestHotspots(unittest.TestCase):
    def test_score_formula(self):
        files = [
            {"path": "a.py", "branches": 10},
            {"path": "b.py", "branches": 5},
        ]
        churn = {"a.py": 4, "b.py": 4}
        top = scan.score_hotspots(files, churn)
        self.assertEqual(top[0]["path"], "a.py")
        self.assertEqual(top[0]["score"], 1.0)
        self.assertEqual(top[1]["score"], 0.7)

    def test_tie_break_by_path(self):
        files = [{"path": "b.py", "branches": 2}, {"path": "a.py", "branches": 2}]
        top = scan.score_hotspots(files, {})
        self.assertEqual([item["path"] for item in top], ["a.py", "b.py"])

    def test_top_n(self):
        files = [{"path": str(index) + ".py", "branches": index} for index in range(1, 6)]
        top = scan.score_hotspots(files, {}, top=2)
        self.assertEqual(len(top), 2)
        self.assertEqual(top[0]["path"], "5.py")

    def test_no_git_returns_empty(self):
        repo = TempRepo()
        try:
            repo.write("a.py", "x = 1\n")
            self.assertEqual(scan.git_churn(repo.root, [repo.root / "a.py"]), {})
        finally:
            repo.cleanup()

    def test_zero_everything(self):
        files = [{"path": "a.py", "branches": 0}]
        top = scan.score_hotspots(files, {"a.py": 0})
        self.assertEqual(top[0]["score"], 0.0)


class TestReportAndCli(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.repo.write("a.py", "if x:\n    pass\n# TODO later\n")
        self.repo.write("secret.php", '<?php $api_key = "' + FAKE_STRIPE_KEY + '"; ?>\n')

    def tearDown(self):
        self.repo.cleanup()

    def test_report_schema_keys(self):
        report = scan.build_report(self.repo.root, [], 20)
        expected = {
            "schema_version",
            "root",
            "generated_at",
            "summary",
            "hotspots",
            "entry_points",
            "orphans",
            "todos",
            "secrets",
            "imports",
            "git",
        }
        self.assertEqual(set(report), expected)
        self.assertEqual(report["schema_version"], 1)

    def test_cli_writes_both_files(self):
        out = self.repo.root / "out"
        code = scan.main(["--root", str(self.repo.root), "--out", str(out)])
        self.assertEqual(code, 0)
        self.assertTrue((out / "legacy-scan.json").is_file())
        self.assertTrue((out / "legacy-scan.md").is_file())

    def test_markdown_has_required_headings(self):
        report = scan.build_report(self.repo.root, [], 20)
        text = scan.render_markdown(report)
        for heading in (
            "## Summary",
            "## Hotspots",
            "## Entry Points",
            "## Orphans",
            "## TODOs",
            "## Secrets (redacted)",
            "## Import Graph",
        ):
            self.assertIn(heading, text)

    def test_cli_json_only(self):
        out = self.repo.root / "out"
        scan.main(["--root", str(self.repo.root), "--out", str(out), "--format", "json"])
        self.assertTrue((out / "legacy-scan.json").is_file())
        self.assertFalse((out / "legacy-scan.md").is_file())

    def test_deterministic_modulo_timestamp(self):
        first = scan.build_report(self.repo.root, [], 20)
        second = scan.build_report(self.repo.root, [], 20)
        first.pop("generated_at")
        second.pop("generated_at")
        self.assertEqual(
            json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True)
        )

    def test_bad_args_exit_2(self):
        with self.assertRaises(SystemExit) as caught:
            scan.main(["--nope"])
        self.assertEqual(caught.exception.code, 2)

    def test_secrets_absent_from_markdown(self):
        report = scan.build_report(self.repo.root, [], 20)
        text = scan.render_markdown(report)
        self.assertIn("[REDACTED:stripe-live-key]", text)
        self.assertNotIn("51H8fAkLkdIwHu7ixFAKEKEY0000", text)


class TestTodoSecretRedaction(unittest.TestCase):
    def test_secret_on_todo_line_is_redacted(self):
        text = "# TODO rotate " + FAKE_STRIPE_KEY + " soon\n"
        found = scan.find_todos(text)
        self.assertNotIn("FAKEKEY", found[0]["text"])


if __name__ == "__main__":
    unittest.main()
