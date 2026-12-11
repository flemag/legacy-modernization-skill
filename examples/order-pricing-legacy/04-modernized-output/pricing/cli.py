"""Command-line entry point with the legacy stdin/stdout contract."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_PACKAGE_PARENT = str(Path(__file__).resolve().parent.parent)
if _PACKAGE_PARENT not in sys.path:
    sys.path.insert(0, _PACKAGE_PARENT)

from pricing.calculator import PricingCalculator  # noqa: E402
from pricing.models import Order  # noqa: E402


def quote_to_dict(quote) -> dict:
    return {
        "order_id": quote.order_id,
        "subtotal": quote.subtotal.to_float(),
        "discount": quote.discount.to_float(),
        "shipping": quote.shipping.to_float(),
        "vat": quote.vat.to_float(),
        "total": quote.total.to_float(),
        "lines": [
            {"sku": line.sku, "amount": line.amount.to_float()} for line in quote.lines
        ],
    }


def main() -> int:
    payload = sys.stdin.read()
    order = Order.from_dict(json.loads(payload))
    quote = PricingCalculator().calculate(order)
    sys.stdout.write(json.dumps(quote_to_dict(quote), ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
