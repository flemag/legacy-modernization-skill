"""Tests for scripts/validate-skill.py."""

import datetime
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module():
    spec = importlib.util.spec_from_file_location(
        "validate_skill", ROOT / "scripts" / "validate-skill.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["validate_skill"] = module
    spec.loader.exec_module(module)
    return module


validator = load_module()

# Fictional key assembled from fragments so no scanner matches the source text.
FAKE_STRIPE_KEY = "sk_live_" + "51H8fAkLkdIwHu7ixFAKEKEY0000"

HEADINGS = [
    "Typical Symptoms",
    "Fatal Migration Pitfalls",
    "Mapping Table",
    "Security and Performance Checklist",
    "Automated Tools",
    "Definition of Done",
]


def playbook_text(stack="php-spaghetti", verified="2026-12", headings=None):
    headings = headings or HEADINGS
    lines = [
        "---",
        "stack: " + stack,
        "source: [php]",
        "target: [api]",
        "difficulty: high",
        "risk: high",
        'verified_on: "' + verified + '"',
        'related_references: ["03"]',
        "tools: [rector]",
        "---",
        "",
        "# Playbook",
        "",
    ]
    for heading in headings:
        lines += ["## " + heading, "", "Content.", ""]
    return "\n".join(lines)


def skill_text(lines_count=410):
    body = "\n".join("Line R{} rule.".format(i % 7 + 1) for i in range(lines_count))
    return (
        "---\n"
        "name: legacy-modernizer\n"
        "description: Gated evidence-based modernization of legacy code by AI agents safely.\n"
        "license: MIT\n"
        "version: 0.1.0\n"
        "---\n\n"
        "# Legacy Modernizer\n\n"
        "R1 R2 R3 R4 R5 R6 R7\n\n"
        + body
        + "\n"
    )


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


TODAY = datetime.date(2026, 12, 11)


class TestFrontmatter(unittest.TestCase):
    def test_parse_frontmatter_list(self):
        meta, body = validator.parse_frontmatter(playbook_text())
        self.assertEqual(meta["stack"], "php-spaghetti")
        self.assertEqual(meta["source"], ["php"])
        self.assertIn("## Typical Symptoms", body)

    def test_missing_frontmatter_raises(self):
        with self.assertRaises(ValueError):
            validator.parse_frontmatter("# No frontmatter\n")

    def test_parse_folded_block(self):
        text = "---\nname: x\ndescription: >\n  long text\n  continues here\n---\n\nBody\n"
        meta, _ = validator.parse_frontmatter(text)
        self.assertEqual(meta["description"], "long text continues here")


class TestSkillChecks(unittest.TestCase):
    def test_skill_over_400_lines_fails(self):
        repo = TempRepo()
        try:
            path = repo.write("SKILL.md", skill_text(410))
            issues = validator.check_skill_md(path)
            self.assertTrue(any(issue.code == "SKILL_TOO_LONG" for issue in issues))
        finally:
            repo.cleanup()

    def test_missing_stop_rule_fails(self):
        repo = TempRepo()
        try:
            path = repo.write("SKILL.md", skill_text(20).replace("R7", "RX"))
            issues = validator.check_skill_md(path)
            self.assertTrue(
                any(issue.level == "error" and "R7" in issue.message for issue in issues)
            )
        finally:
            repo.cleanup()

    def test_valid_skill_passes(self):
        repo = TempRepo()
        try:
            path = repo.write("SKILL.md", skill_text(20))
            issues = [i for i in validator.check_skill_md(path) if i.level == "error"]
            self.assertEqual(issues, [])
        finally:
            repo.cleanup()


class TestPlaybookChecks(unittest.TestCase):
    def _check(self, text, today=TODAY):
        repo = TempRepo()
        try:
            path = repo.write("playbooks/x.md", text)
            return validator.check_playbook(path, today=today)
        finally:
            repo.cleanup()

    def test_valid_playbook_no_errors(self):
        issues = self._check(playbook_text())
        self.assertEqual([i for i in issues if i.level == "error"], [])

    def test_missing_heading_fails(self):
        issues = self._check(playbook_text(headings=HEADINGS[:-1]))
        self.assertTrue(any(i.level == "error" for i in issues))

    def test_playbook_heading_out_of_order_fails(self):
        shuffled = [HEADINGS[1], HEADINGS[0]] + HEADINGS[2:]
        issues = self._check(playbook_text(headings=shuffled))
        self.assertTrue(any("order" in i.message for i in issues))

    def test_stale_playbook_warns(self):
        issues = self._check(playbook_text(verified="2024-01"))
        self.assertTrue(any(i.code == "PLAYBOOK_STALE" for i in issues))

    def test_bad_slug_warns(self):
        issues = self._check(playbook_text(stack="PHP_Spaghetti!"))
        self.assertTrue(any(i.code == "PLAYBOOK_BAD_SLUG" for i in issues))

    def test_bad_version_errors(self):
        repo = TempRepo()
        try:
            repo.write("SKILL.md", skill_text(20))
            repo.write("AGENTS.md", "# Agents\n")
            repo.write("README.md", "# Project\n")
            repo.write("LICENSE", "MIT")
            repo.write(
                "skill.json",
                json.dumps({"name": "x", "version": "v1", "license": "MIT"}),
            )
            for name in ("INTAKE-BRIEF.md",):
                repo.write("templates/" + name, "# T\n\n## System Boundary\n")
            issues = validator.check_layout(repo.root)
            self.assertTrue(any("version" in i.message.lower() for i in issues))
        finally:
            repo.cleanup()


def make_valid_repo(repo: TempRepo):
    repo.write("SKILL.md", skill_text(20))
    repo.write("AGENTS.md", "# Agents\n")
    repo.write("LICENSE", "MIT")
    repo.write("README.md", "# legacy-modernizer\n\nA gated workflow.\n")
    repo.write(
        "skill.json",
        json.dumps(
            {"name": "legacy-modernizer", "version": "0.1.0", "license": "MIT"}
        ),
    )
    repo.write("playbooks/php-spaghetti-to-modern-api.md", playbook_text())
    for filename, headings in validator.TEMPLATE_HEADINGS.items():
        body = "".join("\n## {}\nContent.\n".format(h) for h in headings)
        repo.write("templates/" + filename, "# Template\n" + body)
    return repo.root


class TestHygiene(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        make_valid_repo(self.repo)

    def tearDown(self):
        self.repo.cleanup()

    def test_clean_fixture_passes(self):
        issues = validator.run_all(self.repo.root, today=TODAY)
        errors = [i for i in issues if i.level == "error"]
        self.assertEqual(errors, [])

    def test_secret_in_example_fails(self):
        self.repo.write(
            "examples/bad.py",
            'KEY = "' + FAKE_STRIPE_KEY + '"\n',
        )
        issues = validator.check_hygiene(self.repo.root)
        self.assertTrue(any(i.level == "error" for i in issues))

    def test_secret_in_legacy_source_is_exempt(self):
        self.repo.write(
            "examples/order-pricing-legacy/00-legacy-source/pricing.py",
            'KEY = "' + FAKE_STRIPE_KEY + '"\n',
        )
        issues = validator.check_hygiene(self.repo.root)
        self.assertFalse(any(i.level == "error" for i in issues))

    def test_env_file_fails(self):
        self.repo.write(".env", "SECRET=1\n")
        issues = validator.check_hygiene(self.repo.root)
        self.assertTrue(any(i.level == "error" for i in issues))

    def test_strict_promotes_warning(self):
        self.repo.write(
            "playbooks/php-spaghetti-to-modern-api.md",
            playbook_text(verified="2024-01"),
        )
        self.assertEqual(
            validator.main(["--root", str(self.repo.root)]), 0
        )
        self.assertEqual(
            validator.main(["--root", str(self.repo.root), "--strict"]), 1
        )

    def test_cli_json_shape(self):
        import io
        from contextlib import redirect_stdout

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = validator.main(["--root", str(self.repo.root), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertIn("issues", payload)
        self.assertIn("ok", payload)


class TestManifestShape(unittest.TestCase):
    def test_nondict_manifest_errors_not_crashes(self):
        repo = TempRepo()
        try:
            repo.write("SKILL.md", skill_text(20))
            repo.write("AGENTS.md", "# Agents\n")
            repo.write("README.md", "# Project\n")
            repo.write("LICENSE", "MIT")
            repo.write("skill.json", '"just a string"')
            issues = validator.check_layout(repo.root)
            self.assertTrue(any(i.level == "error" for i in issues))
        finally:
            repo.cleanup()


if __name__ == "__main__":
    unittest.main()
