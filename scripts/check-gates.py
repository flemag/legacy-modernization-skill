#!/usr/bin/env python3
"""Gate checker for the legacy-modernizer workflow.

Verifies that each phase produced its required artifacts before the next
phase starts. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

GATE_FILES = {
    "G0": ["INTAKE-BRIEF.md"],
    "G1": ["ARCHAEOLOGY-REPORT.md", "legacy-scan.json"],
    "G2": ["BUSINESS-RULES-CATALOG.md", "QUIRK-LEDGER.md"],
    "G3": ["CHARACTERIZATION-PLAN.md", "03-fixtures"],
    "G4": ["MIGRATION-ROADMAP.md"],
    "G5": ["04-modernized-output", "05-shadow-report"],
}

GATE_HEADINGS = {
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
}

LOOKUP_DIRS = ["", "02-generated-audit", "01-legacy-scan", "03-fixtures", "05-shadow-report"]

PLACEHOLDER_RE = re.compile(
    r"<(?!(?i:/?(br|b|i|em|strong|p|div|span|a|img|ul|ol|li|table|thead|tbody|tr|td|th|h[1-6]|code|pre|blockquote|hr)\b))[A-Za-z][^>\n]{0,60}>|\bTBD\b"
)
PLACEHOLDER_OWNERS = {"", "-", "unknown", "n/a", "na", "none", "tbd"}
SOURCE_LOCATION_RE = re.compile(
    r"^([^:\s]+\.[A-Za-z0-9]+:\d+(-\d+)?|'?[^'\s!]+'?\![A-Z]{1,3}\d+)$"
)
BR_RE = re.compile(r"BR-\d{3}")
QUIRK_RE = re.compile(r"QUIRK-\d{3}")


@dataclass
class GateResult:
    phase: int
    name: str
    status: str
    reasons: list[str] = field(default_factory=list)


def resolve_artifact(root: Path, name: str) -> Path | None:
    for directory in LOOKUP_DIRS:
        candidate = Path(root) / directory / name if directory else Path(root) / name
        if candidate.exists():
            return candidate
    return None


def _headings(text: str) -> list[str]:
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def _check_markdown(path: Path) -> list[str]:
    reasons: list[str] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return ["cannot read {}: {}".format(path, error)]
    if len(re.sub(r"\s", "", text)) < 40:
        reasons.append("{} is empty or too short".format(path.name))
    if PLACEHOLDER_RE.search(text):
        reasons.append("{} still contains a placeholder".format(path.name))
    required = GATE_HEADINGS.get(path.name, [])
    found = _headings(text)
    for heading in required:
        if heading not in found:
            reasons.append("{} missing heading '## {}'".format(path.name, heading))
    return reasons


def _parse_table(text: str, required: list[str]) -> list[dict]:
    rows: list[dict] = []
    lines = text.splitlines()
    header_index = None
    columns: list[str] = []
    for index, line in enumerate(lines):
        if not line.strip().startswith("|"):
            if header_index is not None and rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        lowered = [cell.lower().replace(" ", "-") for cell in cells]
        if header_index is None:
            if all(name in lowered for name in required):
                header_index = index
                columns = lowered
            continue
        if all(set(cell) <= set("-: ") for cell in cells if cell):
            continue
        if len(cells) != len(columns):
            continue
        rows.append(dict(zip(columns, cells)))
    return rows


def parse_business_rules(text: str) -> list[dict]:
    rules = []
    for row in _parse_table(text, ["id", "rule", "source", "owner"]):
        if BR_RE.search(row.get("id", "")):
            rules.append(
                {
                    "id": row["id"],
                    "rule": row.get("rule", ""),
                    "source": row.get("source", ""),
                    "owner": row.get("owner", ""),
                }
            )
    return rules


def parse_quirks(text: str) -> list[dict]:
    quirks = []
    for row in _parse_table(text, ["id", "owner", "status"]):
        if QUIRK_RE.search(row.get("id", "")):
            quirks.append(
                {
                    "id": row["id"],
                    "owner": row.get("owner", ""),
                    "status": row.get("status", ""),
                    "decision": row.get("decision", ""),
                }
            )
    return quirks


def evaluate_gate(phase: int, root: Path, state: dict | None = None) -> GateResult:
    name = "G{}".format(phase)
    result = GateResult(phase=phase, name=name, status="passed")
    root = Path(root)
    if name not in GATE_FILES:
        result.status = "failed"
        result.reasons.append("unknown gate {}".format(name))
        return result

    for filename in GATE_FILES[name]:
        path = resolve_artifact(root, filename)
        if path is None:
            result.reasons.append("missing artifact: {}".format(filename))
            continue
        if path.is_dir():
            if not any(path.iterdir()):
                result.reasons.append("empty directory: {}".format(filename))
            continue
        if filename.endswith(".json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                result.reasons.append("invalid JSON: {}".format(filename))
                continue
            if not data:
                result.reasons.append("empty JSON artifact: {}".format(filename))
            continue
        result.reasons.extend(_check_markdown(path))

    if name == "G2":
        catalog_path = resolve_artifact(root, "BUSINESS-RULES-CATALOG.md")
        ledger_path = resolve_artifact(root, "QUIRK-LEDGER.md")
        if catalog_path:
            rules = parse_business_rules(
                catalog_path.read_text(encoding="utf-8", errors="replace")
            )
            if not rules:
                result.reasons.append("no BR-xxx rule found in catalog")
            for rule in rules:
                for key in ("rule", "source", "owner"):
                    if not rule[key]:
                        result.reasons.append(
                            "{} has empty {}".format(rule["id"], key)
                        )
                if rule["owner"].strip().lower() in PLACEHOLDER_OWNERS:
                    result.reasons.append(
                        "{} has no real owner".format(rule["id"])
                    )
                if not SOURCE_LOCATION_RE.match(rule["source"].strip()):
                    result.reasons.append(
                        "{} source must look like file.py:123".format(rule["id"])
                    )
        if ledger_path:
            quirks = parse_quirks(
                ledger_path.read_text(encoding="utf-8", errors="replace")
            )
            for quirk in quirks:
                if quirk["owner"].strip().lower() in PLACEHOLDER_OWNERS:
                    result.reasons.append(
                        "{} has no real owner".format(quirk["id"])
                    )
                if not quirk["status"]:
                    result.reasons.append(
                        "{} has no status".format(quirk["id"])
                    )

    if phase >= 3:
        evidence = check_gate_evidence(phase, root)
        for reason in evidence.reasons:
            if reason not in result.reasons:
                result.reasons.append(reason)

    result.status = "passed" if not result.reasons else "failed"
    return result


def load_state(path: Path) -> dict:
    default = {"version": 1, "phase": 0, "gates": {}, "lots": [], "quirks_open": 0}
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def check_readonly(root: Path) -> list[str]:
    try:
        result = subprocess.run(
            ["git", "-C", str(Path(root)), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    if result.returncode != 0:
        return []
    violations = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        # git status paths are repo-root relative; the gate root may be a
        # subdirectory (the worked example). Normalize before comparing,
        # and ignore paths outside the gate root entirely.
        outside_root = False
        try:
            top = subprocess.run(
                ["git", "-C", str(Path(root)), "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if top.returncode == 0:
                prefix = Path(root).resolve().relative_to(Path(top.stdout.strip()).resolve()).as_posix()
                if prefix not in (".", ""):
                    if path == prefix or path.startswith(prefix + "/"):
                        path = path[len(prefix) + 1 :]
                    else:
                        outside_root = True
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
        if outside_root:
            continue
        parts = Path(path).parts
        deliverable_dirs = {
            "reports",
            "01-legacy-scan",
            "02-generated-audit",
            "03-fixtures",
            "05-shadow-report",
        }
        if path == "migration-state.json" or (parts and parts[0] in deliverable_dirs):
            continue
        violations.append(path)
    return violations


def _find_diff_report(root: Path) -> Path | None:
    root = Path(root)
    for candidate in (
        root / "reports" / "diff-report.json",
        root / "03-fixtures" / "diff-report.json",
        root / "05-shadow-report" / "diff-report.json",
        root / "diff-report.json",
    ):
        if candidate.is_file():
            return candidate
    return None


def check_gate_evidence(phase: int, root: Path) -> GateResult:
    name = "G{}".format(phase)
    result = GateResult(phase=phase, name=name, status="passed")
    root = Path(root)

    if name == "G3":
        plan = resolve_artifact(root, "CHARACTERIZATION-PLAN.md")
        if plan is None:
            result.reasons.append("missing artifact: CHARACTERIZATION-PLAN.md")
        else:
            text = plan.read_text(encoding="utf-8", errors="replace")
            if not re.search(r"legacy_tests_passed:\s*100\b", text):
                result.reasons.append(
                    "CHARACTERIZATION-PLAN.md must state legacy_tests_passed: 100"
                )
        fixtures = resolve_artifact(root, "03-fixtures")
        if fixtures is None or not any(fixtures.rglob("*.json")):
            result.reasons.append("03-fixtures contains no JSON case")

    if name == "G4":
        roadmap = resolve_artifact(root, "MIGRATION-ROADMAP.md")
        if roadmap is None:
            result.reasons.append("missing artifact: MIGRATION-ROADMAP.md")
        else:
            text = roadmap.read_text(encoding="utf-8", errors="replace")
            lots = _parse_table(text, ["id", "flag", "rollback", "parity"])
            lots = [lot for lot in lots if lot.get("id", "").startswith("LOT-")]
            if not lots:
                result.reasons.append("no LOT-xx row found in roadmap")
            for lot in lots:
                for key in ("flag", "rollback", "parity"):
                    if not lot.get(key):
                        result.reasons.append(
                            "{} has empty {}".format(lot["id"], key)
                        )

    if name == "G5":
        report_path = _find_diff_report(root)
        if report_path is None:
            result.reasons.append("missing diff-report.json")
        else:
            try:
                report = json.loads(report_path.read_text(encoding="utf-8"))
            except ValueError:
                result.reasons.append("diff-report.json is not valid JSON")
                report = None
            if report is not None and report.get("unaccepted_mismatches", 1) != 0:
                result.reasons.append(
                    "diff report still has unaccepted mismatches"
                )
        ledger = resolve_artifact(root, "QUIRK-LEDGER.md")
        if ledger is not None and ledger.is_file():
            quirks = parse_quirks(
                ledger.read_text(encoding="utf-8", errors="replace")
            )
            for quirk in quirks:
                if (
                    quirk["status"] == "unknown"
                    and quirk["decision"] == "remove"
                ):
                    result.reasons.append(
                        "{} is unknown and marked for removal".format(quirk["id"])
                    )

    result.status = "passed" if not result.reasons else "failed"
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="check-gates.py",
        description="Verify legacy modernization phase gates.",
    )
    parser.add_argument("--root", default=".")
    parser.add_argument("--phase", type=int, required=True, choices=list(range(0, 6)))
    parser.add_argument("--state", default="migration-state.json")
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print("check-gates: root is not a directory", file=sys.stderr)
        return 2
    state_path = Path(args.state)
    if not state_path.is_absolute():
        state_path = root / state_path
    state = load_state(state_path)
    result = evaluate_gate(args.phase, root, state)
    if result.status == "passed" and args.phase >= 3:
        evidence = check_gate_evidence(args.phase, root)
        result.reasons.extend(evidence.reasons)
        result.status = "passed" if not result.reasons else "failed"
    if args.phase == 0:
        for violation in check_readonly(root):
            result.reasons.append("read-only violation: {}".format(violation))
        result.status = "passed" if not result.reasons else "failed"
    payload = {
        "phase": result.phase,
        "name": result.name,
        "status": result.status,
        "reasons": result.reasons,
    }
    if args.as_json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print("{}: {}".format(result.name, result.status))
        for reason in result.reasons:
            print("  - {}".format(reason))
    return 0 if result.status == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
