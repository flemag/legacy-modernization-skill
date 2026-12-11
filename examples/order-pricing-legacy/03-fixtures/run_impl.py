#!/usr/bin/env python3
"""Run one implementation (legacy or modern) over every fixture case.

The implementation under test is any command reading one JSON order on
stdin and writing one JSON result on stdout.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def run_one(command, payload):
    try:
        result = subprocess.run(
            command, shell=True, input=json.dumps(payload),
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return None, str(error)
    if result.returncode != 0:
        return None, "exit {}: {}".format(result.returncode, (result.stderr or "")[:300])
    try:
        return json.loads(result.stdout), None
    except ValueError:
        return None, "output is not valid JSON"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="run_impl.py")
    parser.add_argument("--cmd", required=True)
    parser.add_argument("--cases", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    rows = []
    ok = 0
    for path in sorted(Path(args.cases).glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        output, error = run_one(args.cmd, case["input"])
        if error is not None:
            rows.append({"id": case["id"], "status": "error", "error": error})
        else:
            ok += 1
            rows.append({"id": case["id"], "status": "ok", "output": output})
    report = {
        "cases": rows,
        "summary": {"total": len(rows), "ok": ok, "error": len(rows) - ok},
    }
    Path(args.out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("run_impl: {}/{} ok".format(ok, len(rows)))
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
