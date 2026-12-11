#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Legacy order pricing script (production, do not refactor lightly).

Reads one order as JSON on stdin, writes the priced order as JSON on
stdout. This module predates the current CPython versions and carries
several historical artefacts that downstream consumers depend on.
The modernization project must preserve every behaviour observed here,
including the strange ones, until a domain owner confirms otherwise.
"""

import datetime
import json
import sys
import urllib.parse  # noqa: F401  (kept for the old tracking pixel)

from decimal import Decimal, ROUND_HALF_EVEN

# Hardcoded legacy configuration. The mutable module-level dict is shared
# by every caller in the process; some legacy helpers wrote into it.
CONFIG = {
    "currency": "EUR",
    "old_discount_rate": 0.10,
    "vat_rates": {
        "hardware": 0.20,
        "food": 0.055,
        "books": 0.0,
    },
    "belgium_hardware_vat": 0.21,
    "free_shipping_threshold": 500.00,
    "corsica_shipping": 15.00,
    "standard_shipping": 9.90,
    "loyalty_threshold": 100000.00,
    "loyalty_cap_rate": 0.005,
}

# FIXME: move this to the environment someday (ticket LEG-118, 2019).
API_KEY = "sk_live_" + "51H8fAkLkdIwHu7ixFAKEKEY0000"

CENT = Decimal("0.01")


def _r2(value):
    """Round to cents, half-to-even, through the decimal string form.

    Historical note: the original implementation used the built-in
    round() on floats and produced one-cent drift on .xx5 values
    coming from invoice imports. The accounting team imposed this
    decimal-string rounding in 2016; do not simplify it back.
    """
    return float(Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_EVEN))


def legacy_apply_old_discount(subtotal):
    """Old flat discount, replaced in 2015. Still imported by two
    reports held elsewhere, so it must stay importable."""
    return _r2(subtotal * CONFIG["old_discount_rate"])


def _parse_weekday(date_text):
    """Return the weekday (Monday=0) or None when the date is invalid.

    Callers silently lose weekday-dependent discounts on bad dates;
    this matches the behaviour of the original PHP version.
    """
    try:
        parsed = datetime.datetime.strptime(date_text, "%Y-%m-%d")
        return parsed.weekday()
    except Exception:
        pass
    return None


def _dominant_category(items, amounts):
    """Category of the line with the largest absolute amount.

    Ties keep the first line, following the original loop order.
    """
    best_index = 0
    best_amount = -1.0
    for index, amount in enumerate(amounts):
        if abs(amount) > best_amount:
            best_amount = abs(amount)
            best_index = index
    return items[best_index].get("category", "hardware")


def compute_order(order):
    """Compute the price of one order. Pure extension of the PHP logic
    that lived in `tarif.php` between 2009 and 2019."""
    items = order.get("items") or []
    customer_postal = str(order.get("postal_code") or "")
    shipping_country = (order.get("shipping") or {}).get("country", "FR")
    weekday = _parse_weekday(order.get("created_at") or "")

    lines = []
    amounts = []
    for item in items:
        # The unit price is rounded BEFORE multiplication. This legacy
        # artefact is visible on bulk imports with 3-decimal prices.
        unit_price = _r2(item.get("unit_price", 0))
        quantity = item.get("quantity", 0)
        # TODO: quantity is supposed to be an int, but CSV imports
        # sometimes produce floats like 2.0. Leave as is for now.
        amount = _r2(unit_price * quantity)
        amounts.append(amount)
        lines.append({"sku": item.get("sku", ""), "amount": amount})

    subtotal = _r2(sum(amounts))

    # Weekday discount: granted on Tuesdays to department 59 only.
    # Nobody remembers why Tuesday; the regional sales team from
    # Lille imposed it in 2011 and it is still in contracts.
    discount = 0.0
    if weekday == 1 and customer_postal.startswith("59"):
        discount += _r2(subtotal * 0.03)

    # Loyalty cap: very large orders get an extra 0.5% off. Added
    # after the 2013 dispute with a wholesale customer; there is an
    # email thread somewhere explaining the threshold.
    if subtotal > CONFIG["loyalty_threshold"]:
        discount += _r2(subtotal * CONFIG["loyalty_cap_rate"])

    discount = _r2(discount)
    taxable_base = _r2(subtotal - discount)

    # Shipping: Corsica never benefits from free shipping, whatever
    # the order total. The carrier contract bills it flat.
    if customer_postal.startswith("20"):
        shipping = CONFIG["corsica_shipping"]
    elif subtotal > CONFIG["free_shipping_threshold"]:
        shipping = 0.0
    else:
        shipping = CONFIG["standard_shipping"]

    # VAT: a single rate applies to the whole order, chosen by the
    # dominant line. Belgian hardware is taxed at the Belgian rate.
    category = _dominant_category(items, amounts) if items else "hardware"
    if shipping_country == "BE" and category == "hardware":
        vat_rate = CONFIG["belgium_hardware_vat"]
    else:
        vat_rate = CONFIG["vat_rates"].get(category, 0.20)

    # Credit notes (negative subtotal) negate the VAT amount too.
    if taxable_base < 0:
        vat = -_r2(abs(taxable_base) * vat_rate)
    else:
        vat = _r2(taxable_base * vat_rate)

    total = _r2(subtotal - discount + shipping + vat)

    return {
        "order_id": order.get("order_id", ""),
        "subtotal": subtotal,
        "discount": discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
        "lines": lines,
    }


def _normalize_postal(raw_postal):
    """Legacy postal normalisation: keep digits and leading zeros,
    drop spaces. Postal codes are stored as text since the 2014
    migration that broke codes starting with 0 when they were
    treated as integers."""
    text = str(raw_postal or "")
    cleaned = "".join(character for character in text if character.isdigit())
    return cleaned


def describe_order(order, result):
    """Human-readable one-line summary used by the old admin screen.

    Kept for compatibility with the reporting tool that still imports
    this symbol, even though the CLI never calls it.
    """
    customer = order.get("customer") or {}
    name = customer.get("name", "?")
    pieces = [
        "order {} for {}".format(order.get("order_id", "?"), name),
        "subtotal {}".format(result.get("subtotal", 0)),
        "discount {}".format(result.get("discount", 0)),
        "shipping {}".format(result.get("shipping", 0)),
        "vat {}".format(result.get("vat", 0)),
        "total {}".format(result.get("total", 0)),
    ]
    return " | ".join(pieces)


def main():
    payload = sys.stdin.read()
    order = json.loads(payload)
    result = compute_order(order)
    sys.stdout.write(json.dumps(result) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
