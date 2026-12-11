#!/usr/bin/env python3
"""Cartography scan for legacy repositories.

Reads source files, reports complexity, imports, entry points, TODOs and
likely secrets. Standard library only. Never prints a secret value.
"""

from __future__ import annotations

import argparse
import datetime
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCHEMA_VERSION = 1

LANGUAGE_BY_EXT = {
    ".py": "python",
    ".php": "php",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cs": "csharp",
    ".sql": "sql",
    ".vbs": "vbscript",
    ".bas": "vbscript",
    ".pl": "perl",
    ".pm": "perl",
    ".cob": "cobol",
    ".cbl": "cobol",
    ".rb": "ruby",
    ".go": "go",
    ".phtml": "php",
}

DEFAULT_EXCLUDES = ["vendor/**", "node_modules/**", "dist/**"]


def language_for(path: Path) -> str:
    return LANGUAGE_BY_EXT.get(path.suffix.lower(), "unknown")


def discover_files(root: Path, exclude: list[str] | None = None) -> list[Path]:
    """Return repository files, skipping hidden dirs and excluded globs."""
    root = Path(root)
    excludes = list(exclude or [])
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name for name in dirnames if not name.startswith(".") and name != "__pycache__"
        )
        for name in sorted(filenames):
            if name.startswith(".") and name not in (".env",):
                continue
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if any(fnmatch.fnmatch(rel, pattern) for pattern in excludes):
                continue
            found.append(path)
    return found


def read_text(path: Path) -> tuple[str, str]:
    """Decode a source file with a utf-8, cp1252, latin-1 fallback chain.

    Binary files return ("", "binary").
    """
    try:
        raw = Path(path).read_bytes()
    except OSError:
        return "", "binary"
    if b"\x00" in raw[:4096]:
        return "", "binary"
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace"), "latin-1"


BRANCH_KEYWORDS = (
    "if",
    "elif",
    "else",
    "for",
    "while",
    "case",
    "catch",
    "when",
    "switch",
)

TODO_PATTERN = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")

SECRET_PATTERNS = [
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("stripe-live-key", re.compile(r"sk_live_[0-9a-zA-Z]{24,}")),
    (
        "generic-secret-assignment",
        re.compile(
            r"(?i)(password|passwd|secret|api[_-]?key|token)\s*[:=]\s*"
            r"['\"][^'\"]{8,}['\"]"
        ),
    ),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "jwt",
        re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ),
]


def count_branches(lines: list[str], language: str) -> int:
    count = 0
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//", "*", "/*")):
            continue
        for keyword in BRANCH_KEYWORDS:
            if re.search(r"\b" + keyword + r"\b", stripped):
                count += 1
        count += len(re.findall(r"&&|\|\|", stripped))
        if re.search(r"\?\s*[^:]+:", stripped):
            count += 1
    return count


def max_nesting(lines: list[str]) -> int:
    depth = 0
    for line in lines:
        if not line.strip():
            continue
        expanded = line.replace("\t", "    ")
        indent = len(expanded) - len(expanded.lstrip(" "))
        depth = max(depth, indent // 4)
    return depth


def _redact_text(text: str) -> str:
    """Replace secret-shaped substrings so report text never carries them."""
    redacted = text
    for kind, pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED:" + kind + "]", redacted)
    return redacted


def find_todos(text: str) -> list[dict]:
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = TODO_PATTERN.search(line)
        if match:
            found.append(
                {
                    "line": number,
                    "kind": match.group(1),
                    "text": _redact_text(line.strip())[:200],
                }
            )
    return found


def find_secrets(text: str) -> list[dict]:
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                found.append(
                    {
                        "line": number,
                        "kind": kind,
                        "preview": "[REDACTED:" + kind + "]",
                    }
                )
    return found


def scan_file(path: Path, root: Path) -> dict:
    text, encoding = read_text(path)
    rel = Path(path).relative_to(root).as_posix()
    if encoding == "binary":
        return {
            "path": rel,
            "language": "binary",
            "lines": 0,
            "branches": 0,
            "max_nesting": 0,
            "long_functions": 0,
            "todos": [],
            "secrets": [],
        }
    lines = text.splitlines()
    return {
        "path": rel,
        "language": language_for(Path(path)),
        "lines": len(lines),
        "branches": count_branches(lines, language_for(Path(path))),
        "max_nesting": max_nesting(lines),
        "long_functions": sum(1 for line in lines if len(line) > 200),
        "todos": find_todos(text),
        "secrets": find_secrets(text),
    }


ENTRY_NAMES = {
    "main.py",
    "index.php",
    "manage.py",
    "wsgi.py",
    "app.py",
    "cli.py",
    "setup.py",
    "server.js",
    "app.js",
    "index.js",
}

PY_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.MULTILINE
)
PHP_IMPORT_RE = re.compile(
    r"(?:include|require)(?:_once)?\s*\(?\s*['\"]([^'\"]+)['\"]"
)
JS_IMPORT_RE = re.compile(
    r"(?:from\s+['\"]([^'\"]+)['\"]|require\(\s*['\"]([^'\"]+)['\"]\s*\))"
)


def _python_module_index(files: list[Path], root: Path) -> dict[str, str]:
    """Map dotted module names to repo-relative paths."""
    index: dict[str, str] = {}
    for path in files:
        rel = Path(path).relative_to(root).as_posix()
        if not rel.endswith(".py"):
            continue
        parts = rel[:-3].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
            if not parts:
                continue
        index[".".join(parts)] = rel
    return index


def _resolve_python(raw: str, current_rel: str, index: dict[str, str]) -> str | None:
    if raw.startswith("."):
        dots = len(raw) - len(raw.lstrip("."))
        remainder = raw[dots:]
        base = current_rel.split("/")[:-1]
        if dots > 1:
            base = base[: len(base) - (dots - 1)]
        pieces = [piece for piece in remainder.split(".") if piece]
        candidate = ".".join(base + pieces)
    else:
        candidate = raw
    if candidate in index:
        return index[candidate]
    for module, rel in index.items():
        if candidate == module or module.startswith(candidate + "."):
            return rel
    return None


def build_import_graph(files: list[Path], root: Path) -> dict:
    root = Path(root)
    edges: list[dict] = []
    unresolved: list[str] = []
    known = {
        Path(path).relative_to(root).as_posix(): path for path in files
    }
    python_index = _python_module_index(files, root)

    for path in files:
        rel = Path(path).relative_to(root).as_posix()
        text, encoding = read_text(path)
        if encoding == "binary":
            continue
        extension = Path(path).suffix.lower()
        raw_targets: list[str] = []
        if extension == ".py":
            for match in PY_IMPORT_RE.finditer(text):
                raw = match.group(1) or match.group(2)
                if raw:
                    raw_targets.append(raw)
        elif extension in (".php", ".phtml"):
            raw_targets.extend(PHP_IMPORT_RE.findall(text))
        elif extension in (".js", ".jsx", ".ts", ".tsx"):
            for pair in JS_IMPORT_RE.findall(text):
                raw = pair[0] or pair[1]
                if raw:
                    raw_targets.append(raw)

        for raw in raw_targets:
            target = None
            if extension == ".py":
                target = _resolve_python(raw, rel, python_index)
            elif extension in (".php", ".phtml"):
                joined = os.path.normpath(
                    os.path.join(os.path.dirname(rel), raw.lstrip("/"))
                ).replace(os.sep, "/")
                for candidate in (joined, joined + ".php"):
                    if candidate in known:
                        target = candidate
                        break
            else:
                base = os.path.dirname(rel)
                joined = os.path.normpath(os.path.join(base, raw)).replace(os.sep, "/")
                for candidate in (
                    raw.lstrip("./"),
                    joined,
                    joined + ".js",
                    joined + ".ts",
                    joined + "/index.js",
                ):
                    if candidate in known:
                        target = candidate
                        break
            if target and target != rel:
                edge = {"from": rel, "to": target}
                if edge not in edges:
                    edges.append(edge)
            elif not target and raw not in unresolved:
                unresolved.append(raw)

    edges.sort(key=lambda item: (item["from"], item["to"]))
    unresolved.sort()
    return {"edges": edges, "unresolved": unresolved}


def detect_entry_points(files: list[Path], root: Path) -> list[dict]:
    root = Path(root)
    found: list[dict] = []
    for path in files:
        rel = Path(path).relative_to(root).as_posix()
        name = Path(path).name
        text, encoding = read_text(path)
        if encoding == "binary":
            continue
        kind = None
        line = 1
        if name in ENTRY_NAMES:
            kind = "python-main" if name.endswith(".py") else "php-index" if name.endswith(".php") else "js-entry"
        elif text.startswith("#!"):
            kind = "shebang"
        else:
            for number, source_line in enumerate(text.splitlines(), start=1):
                if "__name__" in source_line and "__main__" in source_line:
                    kind = "python-main"
                    line = number
                    break
        if kind:
            found.append({"path": rel, "line": line, "kind": kind})
    found.sort(key=lambda item: item["path"])
    return found


def find_orphans(graph: dict, files: list[Path], root: Path) -> list[str]:
    root = Path(root)
    entries = {item["path"] for item in detect_entry_points(files, root)}
    inbound: dict[str, int] = {}
    for edge in graph["edges"]:
        inbound[edge["to"]] = inbound.get(edge["to"], 0) + 1
    orphans = []
    for path in files:
        rel = Path(path).relative_to(root).as_posix()
        if rel in entries or inbound.get(rel, 0) > 0:
            continue
        if Path(path).name.startswith("__init__"):
            continue
        if language_for(Path(path)) == "unknown":
            continue
        orphans.append(rel)
    return sorted(orphans)


def _find_git_root(start: Path) -> Path | None:
    current = Path(start).resolve()
    for candidate in [current] + list(current.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def git_churn(root: Path, files: list[Path]) -> dict[str, int]:
    root = Path(root)
    repo = _find_git_root(root)
    if repo is None:
        return {}
    churn: dict[str, int] = {}
    for path in files:
        try:
            rel = Path(path).resolve().relative_to(repo).as_posix()
        except ValueError:
            continue
        try:
            result = subprocess.run(
                [
                    "git",
                    "-C",
                    str(repo),
                    "log",
                    "--numstat",
                    "--format=",
                    "--since=365.days",
                    "--",
                    rel,
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError, ValueError):
            return {}
        if result.returncode != 0:
            continue
        count = sum(1 for line in result.stdout.splitlines() if line.strip())
        churn[Path(path).relative_to(root).as_posix()] = count
    return churn


def score_hotspots(
    files: list[dict], churn: dict[str, int], top: int = 20
) -> list[dict]:
    max_branches = max((item.get("branches", 0) for item in files), default=0)
    max_churn = max(churn.values(), default=0)
    scored = []
    for item in files:
        entry = dict(item)
        branches = item.get("branches", 0)
        commits = churn.get(item["path"], 0)
        branch_norm = branches / max_branches if max_branches else 0.0
        churn_norm = commits / max_churn if max_churn else 0.0
        entry["churn"] = commits
        entry["score"] = round(0.6 * branch_norm + 0.4 * churn_norm, 4)
        scored.append(entry)
    scored.sort(key=lambda item: (-item["score"], item["path"]))
    return scored[:top]


def build_report(root: Path, exclude: list[str], top: int) -> dict:
    root = Path(root)
    files = discover_files(root, exclude)
    inventory = build_inventory(files, root)
    per_file = [scan_file(path, root) for path in files]
    source_reports = [item for item in per_file if item["language"] != "binary"]
    churn = git_churn(root, files)
    hotspots = score_hotspots(source_reports, churn, top)
    graph = build_import_graph(files, root)
    entry_points = detect_entry_points(files, root)
    orphans = find_orphans(graph, files, root)
    todos = sorted(
        (
            {"path": item["path"], **todo}
            for item in source_reports
            for todo in item["todos"]
        ),
        key=lambda entry: (entry["path"], entry["line"]),
    )
    secrets = sorted(
        (
            {"path": item["path"], **secret}
            for item in source_reports
            for secret in item["secrets"]
        ),
        key=lambda entry: (entry["path"], entry["line"]),
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "root": str(root),
        "generated_at": datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat(),
        "summary": inventory,
        "hotspots": hotspots,
        "entry_points": entry_points,
        "orphans": orphans,
        "todos": todos,
        "secrets": secrets,
        "imports": {
            "edges": graph["edges"],
            "unresolved": graph["unresolved"],
            "count": len(graph["edges"]),
        },
        "git": {
            "available": _find_git_root(root) is not None,
            "files_with_churn": len(churn),
        },
    }


def render_markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# Legacy Scan Report",
        "",
        "> Generated by `legacy-scan.py`. Secret values are redacted.",
        "",
        "Generated at: `{}`".format(report["generated_at"]),
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        "| Files scanned | {} |".format(summary["files"]),
        "| Lines | {} |".format(summary["lines"]),
        "| Bytes | {} |".format(summary["bytes"]),
        "| Skipped binary files | {} |".format(summary["skipped_binary"]),
        "",
        "| Language | Files |",
        "| --- | --- |",
    ]
    for language, count in summary["by_language"].items():
        lines.append("| {} | {} |".format(language, count))
    lines += ["", "## Hotspots", "", "| Path | Score | Branches | Churn |", "| --- | --- | --- | --- |"]
    for item in report["hotspots"]:
        lines.append(
            "| `{}` | {} | {} | {} |".format(
                item["path"], item["score"], item["branches"], item["churn"]
            )
        )
    lines += ["", "## Entry Points", ""]
    if report["entry_points"]:
        for item in report["entry_points"]:
            lines.append("- `{}` line {} ({})".format(item["path"], item["line"], item["kind"]))
    else:
        lines.append("None detected.")
    lines += ["", "## Orphans", ""]
    lines += ["- `{}`".format(path) for path in report["orphans"]] or ["None detected."]
    lines += ["", "## TODOs", ""]
    lines += [
        "- `{}:{}` {} — {}".format(item["path"], item["line"], item["kind"], item["text"])
        for item in report["todos"]
    ] or ["None detected."]
    lines += ["", "## Secrets (redacted)", ""]
    lines += [
        "- `{}:{}` {}".format(item["path"], item["line"], item["preview"])
        for item in report["secrets"]
    ] or ["None detected."]
    lines += ["", "## Import Graph", ""]
    if report["imports"]["edges"]:
        for edge in report["imports"]["edges"]:
            lines.append("- `{}` -> `{}`".format(edge["from"], edge["to"]))
    else:
        lines.append("No resolvable imports.")
    if report["imports"]["unresolved"]:
        lines += ["", "Unresolved: " + ", ".join(report["imports"]["unresolved"])]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="legacy-scan.py", description="Cartography scan for legacy repositories."
    )
    parser.add_argument("--root", required=True)
    parser.add_argument("--out", default="reports")
    parser.add_argument("--format", choices=["json", "md", "both"], default="both")
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--exclude", action="append", default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print("legacy-scan: root is not a directory: {}".format(root), file=sys.stderr)
        return 2
    excludes = DEFAULT_EXCLUDES if args.exclude is None else args.exclude
    report = build_report(root, excludes, args.top)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.format in ("json", "both"):
        (out / "legacy-scan.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    if args.format in ("md", "both"):
        (out / "legacy-scan.md").write_text(
            render_markdown(report), encoding="utf-8"
        )
    print("legacy-scan: {} files, {} hotspots".format(
        report["summary"]["files"], len(report["hotspots"])
    ))
    return 0


def build_inventory(files: list[Path], root: Path) -> dict:
    root = Path(root)
    by_language: dict[str, int] = {}
    total_lines = 0
    total_bytes = 0
    skipped_binary = 0
    counted = 0
    for path in files:
        text, encoding = read_text(path)
        if encoding == "binary":
            skipped_binary += 1
            continue
        counted += 1
        language = language_for(path)
        by_language[language] = by_language.get(language, 0) + 1
        total_lines += len(text.splitlines())
        try:
            total_bytes += path.stat().st_size
        except OSError:
            pass
    return {
        "files": counted,
        "lines": total_lines,
        "bytes": total_bytes,
        "by_language": dict(sorted(by_language.items())),
        "skipped_binary": skipped_binary,
    }


if __name__ == "__main__":
    sys.exit(main())
