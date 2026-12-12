#!/usr/bin/env python3
"""Spreadsheet cartography for .xlsx/.xlsm workbooks.

Standard library only (zipfile + XML). Extracts sheets, formulas with
their stored (cached) values, validations, defined names, external
links, volatile functions and cached errors. Never modifies the file.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

SCHEMA_VERSION = 1

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"

VOLATILE_FUNCTIONS = ("TODAY(", "NOW(", "RAND(", "INDIRECT(", "OFFSET(")


def _tag(name: str) -> str:
    return "{" + MAIN_NS + "}" + name


def load_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    strings = []
    for si in root.iter(_tag("si")):
        strings.append("".join(node.text or "" for node in si.iter(_tag("t"))))
    return strings


def _sheet_paths(zf: zipfile.ZipFile) -> tuple[list[dict], dict[str, str]]:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    relmap = {
        rel.get("Id"): rel.get("Target")
        for rel in rels_root.iter("{%s}Relationship" % PKG_REL_NS)
    }
    sheets = []
    for sheet in workbook.iter(_tag("sheet")):
        rid = sheet.get("{%s}id" % REL_NS)
        target = relmap.get(rid or "", "")
        path = target if target.startswith("xl/") else "xl/" + target.lstrip("/")
        sheets.append(
            {
                "name": sheet.get("name") or "",
                "state": sheet.get("state"),
                "path": path,
            }
        )
    return sheets, relmap


def _defined_names(zf: zipfile.ZipFile) -> list[dict]:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    names = []
    container = workbook.find(_tag("definedNames"))
    if container is not None:
        for item in container.iter(_tag("definedName")):
            names.append({"name": item.get("name") or "", "ref": item.text or ""})
    return names


def _cell_value(cell, shared: list[str]):
    ctype = cell.get("t")
    raw = cell.findtext(_tag("v"))
    if ctype == "s" and raw is not None:
        try:
            return shared[int(raw)]
        except (ValueError, IndexError):
            return raw
    if ctype == "inlineStr":
        return "".join(node.text or "" for node in cell.iter(_tag("t")))
    return raw


def scan_sheet(zf: zipfile.ZipFile, meta: dict, shared: list[str]) -> dict:
    root = ET.fromstring(zf.read(meta["path"]))
    dimension_el = root.find(_tag("dimension"))
    values: list[dict] = []
    formulas: list[dict] = []
    errors: list[dict] = []
    volatile: list[dict] = []
    cross_sheet: list[dict] = []
    # Excel stores shared formulas once (master cell); followers carry
    # only the shared-type marker. Resolve their text from the master.
    shared_formulas: dict[str, str] = {}
    raw_cells = list(root.iter(_tag("c")))
    for cell in raw_cells:
        f_el = cell.find(_tag("f"))
        if f_el is not None and f_el.get("t") == "shared" and f_el.text:
            shared_formulas[f_el.get("si") or ""] = f_el.text
    for cell in raw_cells:
        ref = cell.get("r") or ""
        formula_el = cell.find(_tag("f"))
        value = _cell_value(cell, shared)
        formula_text = None
        if formula_el is not None:
            formula_text = formula_el.text or shared_formulas.get(formula_el.get("si") or "")
        if formula_text:
            entry = {"ref": ref, "formula": formula_text, "cached": value}
            formulas.append(entry)
            if any(token in formula_text.upper() for token in VOLATILE_FUNCTIONS):
                volatile.append(entry)
            if "!" in formula_text:
                cross_sheet.append(entry)
        elif value is not None and not (
            cell.get("t") == "e" or str(value).startswith("#")
        ):
            values.append({"ref": ref, "value": value})
        if cell.get("t") == "e" or (value is not None and str(value).startswith("#")):
            errors.append({"ref": ref, "cached": value})
    validations = []
    for dv in root.iter(_tag("dataValidation")):
        f1 = dv.findtext(_tag("formula1")) or ""
        validations.append(
            {"sqref": dv.get("sqref") or "", "type": dv.get("type") or "", "formula1": f1}
        )
    merges = [m.get("ref") or "" for m in root.iter(_tag("mergeCell"))]
    conditional = len(list(root.iter(_tag("conditionalFormatting"))))
    return {
        "name": meta["name"],
        "state": meta["state"],
        "dimension": (dimension_el.get("ref") if dimension_el is not None else None),
        "value_cells": len(values),
        "formula_cells": len(formulas),
        "error_cells": len(errors),
        "values": values,
        "formulas": formulas,
        "errors": errors,
        "volatile_formulas": volatile,
        "cross_sheet_formulas": cross_sheet,
        "validations": validations,
        "merged_cells": merges,
        "conditional_formatting_blocks": conditional,
    }


def build_report(path) -> dict:
    path = Path(path)
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        shared = load_shared_strings(zf)
        metas, _ = _sheet_paths(zf)
        defined = _defined_names(zf)
        sheets = [scan_sheet(zf, meta, shared) for meta in metas if meta["path"] in names]
        external = [n for n in names if n.startswith("xl/externalLinks/")]
        macros = "xl/vbaProject.bin" in names
    total_formulas = sum(s["formula_cells"] for s in sheets)
    total_values = sum(s["value_cells"] for s in sheets)
    total_errors = sum(s["error_cells"] for s in sheets)
    return {
        "schema_version": SCHEMA_VERSION,
        "file": str(path),
        "generated_at": datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat(),
        "summary": {
            "sheets": len(sheets),
            "total_formulas": total_formulas,
            "total_values": total_values,
            "cached_errors": total_errors,
            "macros": macros,
            "external_links": external,
        },
        "sheets": sheets,
        "defined_names": defined,
    }


def render_markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# Excel Scan Report",
        "",
        "> Generated by `excel-scan.py` from stored values and formulas.",
        "",
        "File: `{}`".format(report["file"]),
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        "| Sheets | {} |".format(summary["sheets"]),
        "| Formulas | {} |".format(summary["total_formulas"]),
        "| Stored value cells | {} |".format(summary["total_values"]),
        "| Cached errors | {} |".format(summary["cached_errors"]),
        "| Macros (VBA) | {} |".format("yes" if summary["macros"] else "no"),
        "| External link parts | {} |".format(len(summary["external_links"])),
        "",
        "## Sheets",
        "",
        "| Sheet | State | Dimension | Values | Formulas | Errors |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for sheet in report["sheets"]:
        lines.append(
            "| {} | {} | {} | {} | {} | {} |".format(
                sheet["name"],
                sheet["state"] or "visible",
                sheet["dimension"] or "?",
                sheet["value_cells"],
                sheet["formula_cells"],
                sheet["error_cells"],
            )
        )
    lines += ["", "## Errors", ""]
    has_errors = False
    for sheet in report["sheets"]:
        for error in sheet["errors"]:
            has_errors = True
            lines.append(
                "- `{}`!{} = {}".format(sheet["name"], error["ref"], error["cached"])
            )
    if not has_errors:
        lines.append("None cached.")
    lines += ["", "## Volatile Formulas", ""]
    has_volatile = False
    for sheet in report["sheets"]:
        for entry in sheet["volatile_formulas"]:
            has_volatile = True
            lines.append(
                "- `{}`!{} ={}".format(sheet["name"], entry["ref"], entry["formula"])
            )
    if not has_volatile:
        lines.append("None detected.")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="excel-scan.py", description="Cartography scan for .xlsx/.xlsm workbooks."
    )
    parser.add_argument("--file", required=True)
    parser.add_argument("--out", default="reports/excel-scan")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    path = Path(args.file)
    if not path.is_file():
        print("excel-scan: file not found: {}".format(path), file=sys.stderr)
        return 2
    try:
        report = build_report(path)
    except (zipfile.BadZipFile, OSError, ET.ParseError) as error:
        print("excel-scan: cannot read workbook: {}".format(error), file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "excel-scan.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out / "excel-scan.md").write_text(render_markdown(report), encoding="utf-8")
    print(
        "excel-scan: {} sheets, {} formulas, {} cached errors".format(
            report["summary"]["sheets"],
            report["summary"]["total_formulas"],
            report["summary"]["cached_errors"],
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
