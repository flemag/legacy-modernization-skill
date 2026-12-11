#!/usr/bin/env python3
"""Validate the legacy-modernizer repository structure.

Standard library only. Exit 0 when no error-level issue is found.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REQUIRED_FILES = ["SKILL.md", "AGENTS.md", "README.md", "LICENSE", "skill.json"]
REQUIRED_SKILL_KEYS = ["name", "description", "license", "version"]
REQUIRED_PLAYBOOK_KEYS = [
    "stack",
    "source",
    "target",
    "difficulty",
    "risk",
    "verified_on",
    "related_references",
    "tools",
]
PLAYBOOK_HEADINGS = [
    "Typical Symptoms",
    "Fatal Migration Pitfalls",
    "Mapping Table",
    "Security and Performance Checklist",
    "Automated Tools",
    "Definition of Done",
]
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
STOP_RULE_TOKENS = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
MAX_SKILL_LINES = 400
STALE_MONTHS = 18

TEMPLATE_HEADINGS = {
    "INTAKE-BRIEF.md": [
        "System Boundary",
        "Service Continuity",
        "Target Stack",
        "Domain Owners",
        "Secrets Policy",
        "Success Criteria",
    ],
    "ARCHAEOLOGY-REPORT.md": [
        "Scope",
        "Entry Points",
        "Data Lifecycle",
        "Dependency Map",
        "Dangerous Couplings",
        "Dead Code",
        "Hotspots",
        "Mermaid Flow",
        "Open Questions",
    ],
    "BUSINESS-RULES-CATALOG.md": ["How to Use", "Rules", "Traceability"],
    "QUIRK-LEDGER.md": ["How to Use", "Ledger", "Decisions"],
    "CHARACTERIZATION-PLAN.md": [
        "Harness",
        "Datasets",
        "BR Coverage",
        "Non-testable Behavior",
        "Gate G3 Evidence",
    ],
    "MIGRATION-ROADMAP.md": ["Lots", "Parity Criteria", "Rollback", "Schedule"],
    "ADR-TEMPLATE.md": [
        "Context",
        "Decision",
        "Alternatives",
        "Consequences",
        "Reversal",
    ],
}


@dataclass
class Issue:
    level: str
    code: str
    path: str
    message: str


def _parse_value(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip("\"'") for item in inner.split(",")]
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        raise ValueError("missing frontmatter delimiter")
    lines = text.splitlines()
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise ValueError("unterminated frontmatter")
    meta: dict = {}
    current_key = None
    folded: list[str] = []

    def flush_folded():
        if current_key is not None and folded:
            meta[current_key] = " ".join(folded).strip()

    for line in lines[1:end]:
        if line[:1] in (" ", "\t") and current_key is not None:
            folded.append(line.strip())
            continue
        flush_folded()
        folded = []
        if ":" not in line:
            continue
        key, _, raw = line.partition(":")
        current_key = key.strip()
        if raw.strip() == ">":
            meta[current_key] = ""
        else:
            meta[current_key] = _parse_value(raw)
            current_key = None
    flush_folded()
    body = "\n".join(lines[end + 1 :])
    return meta, body


def _headings(text: str) -> list[str]:
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def check_skill_md(path) -> list[Issue]:
    path = Path(path)
    issues: list[Issue] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return [Issue("error", "SKILL_UNREADABLE", str(path), str(error))]
    line_count = len(text.splitlines())
    if line_count > MAX_SKILL_LINES:
        issues.append(
            Issue(
                "error",
                "SKILL_TOO_LONG",
                str(path),
                "SKILL.md has {} lines, limit is {}".format(line_count, MAX_SKILL_LINES),
            )
        )
    try:
        meta, _ = parse_frontmatter(text)
    except ValueError as error:
        issues.append(Issue("error", "SKILL_FRONTMATTER", str(path), str(error)))
        meta = {}
    for key in REQUIRED_SKILL_KEYS:
        if not meta.get(key):
            issues.append(
                Issue("error", "SKILL_MISSING_KEY", str(path), "missing frontmatter key: " + key)
            )
    description = str(meta.get("description") or "")
    if description and len(description) < 40:
        issues.append(
            Issue("error", "SKILL_SHORT_DESCRIPTION", str(path), "description is shorter than 40 characters")
        )
    for token in STOP_RULE_TOKENS:
        if not re.search(r"\b" + token + r"\b", text):
            issues.append(
                Issue("error", "SKILL_MISSING_STOP_RULE", str(path), "missing stop rule token " + token)
            )
    return issues


def _months_between(then: datetime.date, now: datetime.date) -> int:
    return (now.year - then.year) * 12 + (now.month - then.month) + (
        1 if now.day > then.day else 0
    )


def check_playbook(path, today: datetime.date | None = None) -> list[Issue]:
    path = Path(path)
    today = today or datetime.date.today()
    issues: list[Issue] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return [Issue("error", "PLAYBOOK_UNREADABLE", str(path), str(error))]
    try:
        meta, body = parse_frontmatter(text)
    except ValueError as error:
        return [Issue("error", "PLAYBOOK_FRONTMATTER", str(path), str(error))]
    for key in REQUIRED_PLAYBOOK_KEYS:
        if key not in meta or meta.get(key) in (None, "", []):
            issues.append(
                Issue("error", "PLAYBOOK_MISSING_KEY", str(path), "missing frontmatter key: " + key)
            )
    if meta.get("difficulty") and str(meta["difficulty"]) not in ("low", "medium", "high"):
        issues.append(
            Issue("error", "PLAYBOOK_BAD_DIFFICULTY", str(path), "difficulty must be low, medium or high")
        )
    if meta.get("risk") and str(meta["risk"]) not in ("low", "medium", "high"):
        issues.append(
            Issue("error", "PLAYBOOK_BAD_RISK", str(path), "risk must be low, medium or high")
        )
    stack = str(meta.get("stack") or "")
    if stack and not SLUG_RE.match(stack):
        issues.append(
            Issue("warning", "PLAYBOOK_BAD_SLUG", str(path), "stack is not a lowercase slug: " + stack)
        )
    verified_raw = str(meta.get("verified_on") or "")
    verified = None
    for fmt in ("%Y-%m-%d", "%Y-%m"):
        try:
            verified = datetime.datetime.strptime(verified_raw, fmt).date()
            break
        except ValueError:
            continue
    if verified_raw and verified is None:
        issues.append(
            Issue("error", "PLAYBOOK_BAD_VERIFIED_ON", str(path), "verified_on must be YYYY-MM or YYYY-MM-DD")
        )
    elif verified is not None and _months_between(verified, today) > STALE_MONTHS:
        issues.append(
            Issue("warning", "PLAYBOOK_STALE", str(path), "verified_on {} is older than 18 months".format(verified_raw))
        )
    headings = _headings(body)
    positions = []
    for required in PLAYBOOK_HEADINGS:
        if required not in headings:
            issues.append(
                Issue("error", "PLAYBOOK_MISSING_HEADING", str(path), "missing heading ## " + required)
            )
        else:
            positions.append(headings.index(required))
    if len(positions) == len(PLAYBOOK_HEADINGS) and positions != sorted(positions):
        issues.append(
            Issue("error", "PLAYBOOK_HEADING_ORDER", str(path), "headings are out of order")
        )
    return issues


def check_templates(root) -> list[Issue]:
    root = Path(root)
    issues: list[Issue] = []
    templates_dir = root / "templates"
    for filename, required in TEMPLATE_HEADINGS.items():
        path = templates_dir / filename
        if not path.is_file():
            issues.append(
                Issue("error", "TEMPLATE_MISSING", str(path), "missing template file")
            )
            continue
        headings = _headings(path.read_text(encoding="utf-8", errors="replace"))
        for heading in required:
            if heading not in headings:
                issues.append(
                    Issue("error", "TEMPLATE_HEADING", str(path), "missing heading ## " + heading)
                )
    return issues


def check_layout(root) -> list[Issue]:
    root = Path(root)
    issues: list[Issue] = []
    for name in REQUIRED_FILES:
        if not (root / name).is_file():
            issues.append(Issue("error", "LAYOUT_MISSING", name, "missing required file: " + name))
    manifest = root / "skill.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except ValueError as error:
            issues.append(Issue("error", "MANIFEST_INVALID", str(manifest), str(error)))
        else:
            if not isinstance(data, dict):
                issues.append(Issue("error", "MANIFEST_INVALID", str(manifest), "skill.json must contain a JSON object"))
            else:
                version = str(data.get("version") or "")
                if not VERSION_RE.match(version):
                    issues.append(
                        Issue("error", "MANIFEST_BAD_VERSION", str(manifest), "version must match X.Y.Z, got: " + version)
                    )
    return issues


def _load_secret_patterns():
    import importlib.util

    scan_path = Path(__file__).resolve().parent / "legacy-scan.py"
    if not scan_path.is_file():
        return []
    spec = importlib.util.spec_from_file_location("legacy_scan_validator", scan_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, "SECRET_PATTERNS", [])


def _is_exempt(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    return "00-legacy-source" in Path(rel).parts


def check_hygiene(root) -> list[Issue]:
    root = Path(root)
    issues: list[Issue] = []
    patterns = _load_secret_patterns()
    for base_name in ("examples", "reports", "templates"):
        base = root / base_name
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or _is_exempt(path, root):
                continue
            try:
                raw = path.read_bytes()
            except OSError:
                continue
            if b"\x00" in raw[:4096]:
                continue
            text = raw.decode("utf-8", errors="replace")
            for number, line in enumerate(text.splitlines(), start=1):
                for kind, pattern in patterns:
                    if pattern.search(line):
                        issues.append(
                            Issue(
                                "error",
                                "HYGIENE_SECRET",
                                "{}:{}".format(path.relative_to(root).as_posix(), number),
                                "possible secret ({})".format(kind),
                            )
                        )
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or ".superpowers" in path.parts:
            continue
        if not path.is_file() or _is_exempt(path, root):
            continue
        if path.name == ".env" or path.suffix in (".key", ".pem"):
            issues.append(
                Issue(
                    "error",
                    "HYGIENE_SECRET_FILE",
                    path.relative_to(root).as_posix(),
                    "secret-like file must not be committed",
                )
            )
    readme = root / "README.md"
    if readme.is_file():
        text = readme.read_text(encoding="utf-8", errors="replace")
        if "TODO" in text:
            issues.append(
                Issue("error", "README_TODO", "README.md", "README.md still contains a TODO marker")
            )
    return issues


def run_all(root, today: datetime.date | None = None) -> list[Issue]:
    root = Path(root)
    issues: list[Issue] = []
    issues.extend(check_layout(root))
    skill = root / "SKILL.md"
    if skill.is_file():
        issues.extend(check_skill_md(skill))
    issues.extend(check_templates(root))
    playbooks_dir = root / "playbooks"
    if playbooks_dir.is_dir():
        for path in sorted(playbooks_dir.glob("*.md")):
            issues.extend(check_playbook(path, today=today))
    issues.extend(check_hygiene(root))
    return issues


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="validate-skill.py", description="Validate the legacy-modernizer repository.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print("validate-skill: root is not a directory", file=sys.stderr)
        return 2
    issues = run_all(root)
    errors = [issue for issue in issues if issue.level == "error"]
    warnings = [issue for issue in issues if issue.level == "warning"]
    failed = bool(errors) or (args.strict and bool(warnings))
    if args.as_json:
        payload = {
            "ok": not failed,
            "issues": [
                {"level": i.level, "code": i.code, "path": i.path, "message": i.message}
                for i in issues
            ],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        for issue in issues:
            print("{} {} {}: {}".format(issue.level.upper(), issue.code, issue.path, issue.message))
        print("validate-skill: {} errors, {} warnings".format(len(errors), len(warnings)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
