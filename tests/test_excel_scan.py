"""Tests for scripts/excel-scan.py."""

import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_module():
    spec = importlib.util.spec_from_file_location(
        "excel_scan", ROOT / "scripts" / "excel-scan.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["excel_scan"] = module
    spec.loader.exec_module(module)
    return module


excel_scan = load_module()

WORKBOOK = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
 <sheets><sheet name="2024" sheetId="1" r:id="rId1"/>
 <sheet name="vide" sheetId="2" state="veryHidden" r:id="rId2"/></sheets>
 <definedNames><definedName name="Budget">2024!$A$1:$B$2</definedName></definedNames>
</workbook>"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Id="rId1" Type="x" Target="worksheets/sheet1.xml"/>
 <Relationship Id="rId2" Type="x" Target="worksheets/sheet2.xml"/>
</Relationships>"""

SHEET1 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
 <dimension ref="A1:F40"/>
 <sheetData>
  <row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><f>SUM(C1:C3)</f><v>30</v></c></row>
  <row r="2"><c r="A2"><f>TODAY()</f><v>45402</v></c><c r="B2"><f>SUM(AY487,#REF!)</f><v>#REF!</v><x/></c></row>
  <row r="3"><c r="A3" t="s"><v>1</v></c><c r="B3" t="e"><v>#DIV/0!</v></c></row>
  <row r="5"><c r="B5"><f t="shared" ref="B5:B6" si="0">SUM(B1:B2)</f><v>30</v></c></row>
  <row r="6"><c r="B6"><f t="shared" si="0"/><v>30</v></c></row>
 </sheetData>
 <dataValidations count="1"><dataValidation type="list" sqref="A1:A3"><formula1>"CP,8"</formula1></dataValidation></dataValidations>
 <mergeCells count="1"><mergeCell ref="A1:B1"/></mergeCells>
</worksheet>"""

SHEET2 = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
 <dimension ref="A1:B2"/>
 <sheetData><row r="1"><c r="A1"><v>1</v></c></row></sheetData>
</worksheet>"""

SHARED = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="2">
 <si><t>JANVIER</t></si><si><t>CP</t></si>
</sst>"""

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>"""


def make_xlsx(path: Path) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", WORKBOOK)
        z.writestr("xl/_rels/workbook.xml.rels", RELS)
        z.writestr("xl/worksheets/sheet1.xml", SHEET1)
        z.writestr("xl/worksheets/sheet2.xml", SHEET2)
        z.writestr("xl/sharedStrings.xml", SHARED)
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
    return path


class TestExcelScan(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.path = make_xlsx(self.root / "Suivi Heures.xlsx")

    def tearDown(self):
        self._tmp.cleanup()

    def test_report_sheets_and_counts(self):
        report = excel_scan.build_report(self.path)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual([s["name"] for s in report["sheets"]], ["2024", "vide"])
        first = report["sheets"][0]
        self.assertEqual(first["dimension"], "A1:F40")
        self.assertEqual(first["formula_cells"], 5)
        self.assertEqual(first["value_cells"], 2)
        self.assertEqual(report["summary"]["total_formulas"], 5)
        self.assertFalse(report["summary"]["macros"])

    def test_errors_and_volatile_detected(self):
        report = excel_scan.build_report(self.path)
        first = report["sheets"][0]
        self.assertEqual(first["error_cells"], 2)
        self.assertIn("B2", [e["ref"] for e in first["errors"]])
        self.assertEqual(first["volatile_formulas"][0]["ref"], "A2")
        self.assertEqual(first["validations"][0]["sqref"], "A1:A3")
        self.assertEqual(first["state"], None)
        self.assertEqual(report["sheets"][1]["state"], "veryHidden")

    def test_shared_strings_decoded(self):
        report = excel_scan.build_report(self.path)
        values = {c["ref"]: c["value"] for c in report["sheets"][0]["values"]}
        self.assertEqual(values["A1"], "JANVIER")
        self.assertEqual(values["A3"], "CP")

    def test_shared_formula_followers_resolved(self):
        report = excel_scan.build_report(self.path)
        formulas = {f["ref"]: f["formula"] for f in report["sheets"][0]["formulas"]}
        self.assertEqual(formulas["B5"], "SUM(B1:B2)")
        self.assertEqual(formulas["B6"], "SUM(B1:B2)")

    def test_defined_names(self):
        report = excel_scan.build_report(self.path)
        self.assertEqual(report["defined_names"][0]["name"], "Budget")

    def test_markdown_headings(self):
        text = excel_scan.render_markdown(excel_scan.build_report(self.path))
        for heading in ("# Excel Scan Report", "## Summary", "## Sheets", "## Errors", "## Volatile Formulas"):
            self.assertIn(heading, text)

    def test_cli_writes_files(self):
        out = self.root / "out"
        code = excel_scan.main(["--file", str(self.path), "--out", str(out)])
        self.assertEqual(code, 0)
        self.assertTrue((out / "excel-scan.json").is_file())
        self.assertTrue((out / "excel-scan.md").is_file())
        data = json.loads((out / "excel-scan.json").read_text(encoding="utf-8"))
        self.assertEqual(data["summary"]["total_formulas"], 5)

    def test_missing_file_exit_2(self):
        code = excel_scan.main(["--file", str(self.root / "nope.xlsx")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
