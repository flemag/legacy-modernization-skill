#!/usr/bin/env python3
"""Differential behavior comparison for legacy vs modern implementations.

Standard library only. A runner is any command reading one JSON object
from stdin and writing one JSON object to stdout.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Diff:
    path: str
    kind: str
    expected: object = None
    actual: object = None


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _ignored(path: str, ignore: list[str]) -> bool:
    for pattern in ignore:
        if path == pattern or path.startswith(pattern + ".") or path.startswith(pattern + "["):
            return True
    return False


def compare(expected, actual, tolerance: float = 0.0, ignore: list[str] | None = None, path: str = "$") -> list[Diff]:
    if ignore and _ignored(path, ignore):
        return []
    diffs: list[Diff] = []
    if _is_number(expected) and _is_number(actual):
        threshold = max(tolerance, tolerance * abs(float(expected)), 1e-12)
        if abs(float(expected) - float(actual)) > threshold:
            diffs.append(Diff(path, "value", expected, actual))
        return diffs
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in sorted(expected):
            child = "{}.{}".format(path, key)
            if key not in actual:
                diffs.append(Diff(child, "missing", expected[key], None))
            else:
                diffs.extend(compare(expected[key], actual[key], tolerance, ignore, child))
        for key in sorted(actual):
            if key not in expected:
                diffs.append(Diff("{}.{}".format(path, key), "unexpected", None, actual[key]))
        return diffs
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            diffs.append(Diff(path, "length", len(expected), len(actual)))
        for index, (exp_item, act_item) in enumerate(zip(expected, actual)):
            diffs.extend(
                compare(exp_item, act_item, tolerance, ignore, "{}[{}]".format(path, index))
            )
        return diffs
    if type(expected) is not type(actual):
        diffs.append(Diff(path, "type", expected, actual))
        return diffs
    if expected != actual:
        diffs.append(Diff(path, "value", expected, actual))
    return diffs


def is_match(diffs: list[Diff]) -> bool:
    return not diffs


def load_cases(fixtures_dir) -> list[dict]:
    fixtures_dir = Path(fixtures_dir)
    if not fixtures_dir.is_dir():
        raise ValueError("fixtures directory not found: {}".format(fixtures_dir))
    case_files = sorted(fixtures_dir.glob("*.json"))
    if not case_files:
        raise ValueError("no fixture cases found in {}".format(fixtures_dir))
    cases: list[dict] = []
    seen: set[str] = set()
    for path in case_files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise ValueError("invalid case file {}: {}".format(path, error)) from error
        if not isinstance(data, dict) or "id" not in data or "input" not in data or "expected" not in data:
            raise ValueError("case file {} misses id/input/expected".format(path))
        case_id = str(data["id"])
        if case_id in seen:
            raise ValueError("duplicate case id: {}".format(case_id))
        seen.add(case_id)
        data.setdefault("options", {})
        cases.append(data)
    cases.sort(key=lambda case: case["id"])
    return cases


import argparse
import subprocess
import sys


def run_runner(command: str, payload: dict, timeout: int = 30) -> tuple[dict | None, str | None]:
    try:
        result = subprocess.run(
            command,
            shell=True,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return None, "runner failed to start: {}".format(error)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()[:500]
        return None, "runner exited {}: {}".format(result.returncode, detail)
    try:
        output = json.loads(result.stdout)
    except ValueError:
        return None, "runner output is not valid JSON"
    if not isinstance(output, dict):
        return None, "runner output must be a JSON object"
    return output, None


def _load_accepted(path) -> set[str]:
    if path is None:
        return set()
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    if isinstance(data, list):
        return {str(item) for item in data}
    return set()


def execute(fixtures_dir, legacy_cmd: str, new_cmd: str, tolerance: float, accept_path=None) -> dict:
    accepted_ids = _load_accepted(accept_path)
    rows = []
    unaccepted = 0
    accepted_count = 0
    for case in load_cases(fixtures_dir):
        options = case.get("options") or {}
        case_tolerance = float(options.get("tolerance", tolerance))
        ignore = list(options.get("ignore") or [])
        legacy_out, legacy_error = run_runner(legacy_cmd, case["input"])
        new_out, new_error = run_runner(new_cmd, case["input"])
        if legacy_error or new_error:
            error = legacy_error or new_error
            rows.append(
                {
                    "id": case["id"],
                    "status": "error",
                    "diffs": [{"path": "$", "kind": "runner-error", "expected": None, "actual": error}],
                    "accepted": case["id"] in accepted_ids,
                }
            )
            if case["id"] in accepted_ids:
                accepted_count += 1
            else:
                unaccepted += 1
            continue
        # Golden-master proof has two legs: the new runner must match
        # the recorded legacy outputs, AND the legacy runner must still
        # reproduce them (a drifted legacy baseline invalidates the run).
        new_diffs = compare(case["expected"], new_out, case_tolerance, ignore)
        legacy_diffs = compare(case["expected"], legacy_out, case_tolerance, ignore)
        diffs = list(new_diffs)
        for entry in legacy_diffs:
            legacy_path = "$legacy" if entry.path == "$" else "$legacy" + entry.path[1:]
            diffs.append(Diff(legacy_path, entry.kind, entry.expected, entry.actual))
        serialized = [
            {"path": entry.path, "kind": entry.kind, "expected": entry.expected, "actual": entry.actual}
            for entry in diffs
        ]
        if is_match(diffs):
            status = "match"
        else:
            status = "mismatch"
        is_accepted = case["id"] in accepted_ids
        if status == "mismatch":
            if is_accepted:
                accepted_count += 1
            else:
                unaccepted += 1
        rows.append(
            {"id": case["id"], "status": status, "diffs": serialized, "accepted": is_accepted}
        )
    return {
        "schema_version": 1,
        "unaccepted_mismatches": unaccepted,
        "accepted_mismatches": accepted_count,
        "cases": rows,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="diff-behavior.py", description="Compare legacy and modern behavior on fixtures.")
    parser.add_argument("--fixtures", required=True)
    parser.add_argument("--legacy-cmd", required=True)
    parser.add_argument("--new-cmd", required=True)
    parser.add_argument("--tolerance", type=float, default=0.0)
    parser.add_argument("--json-out", default=None)
    parser.add_argument("--accept-diffs", default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = execute(args.fixtures, args.legacy_cmd, args.new_cmd, args.tolerance, args.accept_diffs)
    except (OSError, ValueError) as error:
        print("diff-behavior: {}".format(error), file=sys.stderr)
        return 2
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("diff-behavior: {} mismatches, {} accepted".format(report["unaccepted_mismatches"], report["accepted_mismatches"]))
    return 1 if report["unaccepted_mismatches"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
