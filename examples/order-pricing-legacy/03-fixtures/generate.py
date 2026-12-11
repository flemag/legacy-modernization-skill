#!/usr/bin/env python3
"""Generate characterization fixtures from the legacy implementation.

Default mode writes cases/*.json. --check regenerates in memory and
fails if any committed fixture differs byte for byte.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "00-legacy-source"))

import pricing  # noqa: E402


def item(sku, category, quantity, unit_price):
    return {
        "sku": sku,
        "name": sku.replace("-", " ").title(),
        "category": category,
        "quantity": quantity,
        "unit_price": unit_price,
    }


def order(order_id, created_at, postal_code, items, country="FR", name="Acme"):
    return {
        "order_id": order_id,
        "created_at": created_at,
        "postal_code": postal_code,
        "customer": {"id": "CUST-1", "name": name, "vip": False},
        "items": items,
        "shipping": {"country": country},
    }


CASES = [
    ("01-nominal", order("ORD-01", "2024-01-03", "75001", [item("HW-1", "hardware", 2, 50.00)])),
    ("02-tuesday-59", order("ORD-02", "2024-01-02", "59100", [item("HW-1", "hardware", 1, 100.00)])),
    ("03-tuesday-other", order("ORD-03", "2024-01-02", "75001", [item("HW-1", "hardware", 1, 100.00)])),
    ("04-corsica-over-500", order("ORD-04", "2024-01-03", "20000", [item("HW-2", "hardware", 1, 600.00)])),
    ("05-boundary-500", order("ORD-05", "2024-01-03", "75001", [item("HW-3", "hardware", 1, 500.00)])),
    ("06-food-vat", order("ORD-06", "2024-01-03", "75001", [item("FD-1", "food", 4, 25.00)])),
    ("07-books-vat", order("ORD-07", "2024-01-03", "75001", [item("BK-1", "books", 3, 40.00)])),
    ("08-mixed-dominant", order("ORD-08", "2024-01-03", "75001", [item("FD-1", "food", 1, 20.00), item("HW-9", "hardware", 1, 200.00)])),
    ("09-credit-line", order("ORD-09", "2024-01-03", "75001", [item("HW-1", "hardware", -2, 50.00)])),
    ("10-loyalty-cap", order("ORD-10", "2024-01-03", "75001", [item("HW-BIG", "hardware", 1, 100001.00)])),
    ("11-belgian-hardware", order("ORD-11", "2024-01-03", "1000", [item("HW-1", "hardware", 1, 100.00)], country="BE")),
    ("12-accented-zero-qty", order("ORD-12", "2024-01-03", "69001", [item("FD-2", "food", 2, 30.00), item("HW-0", "hardware", 0, 999.00)], name="José Müller Ñoño")),
]


def build_payloads():
    payloads = {}
    for slug, payload in CASES:
        expected = pricing.compute_order(payload)
        case = {"id": slug, "input": payload, "expected": expected, "options": {}}
        payloads[slug] = json.dumps(case, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return payloads


def main(argv=None):
    argv = list(argv or sys.argv[1:])
    payloads = build_payloads()
    cases_dir = HERE / "cases"
    if "--check" in argv:
        failures = []
        for slug, text in payloads.items():
            path = cases_dir / (slug + ".json")
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                failures.append(slug)
        if failures:
            print("fixtures out of date: " + ", ".join(failures))
            return 1
        print("fixtures up to date: {}".format(len(payloads)))
        return 0
    cases_dir.mkdir(parents=True, exist_ok=True)
    for slug, text in payloads.items():
        (cases_dir / (slug + ".json")).write_text(text, encoding="utf-8")
    print("wrote {} fixtures".format(len(payloads)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
