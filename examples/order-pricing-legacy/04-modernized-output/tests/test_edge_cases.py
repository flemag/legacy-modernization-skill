"""Edge cases beyond the golden fixtures."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pricing.calculator import PricingCalculator  # noqa: E402
from pricing.models import Order  # noqa: E402
try:
    from test_br_coverage import item, make_order  # noqa: E402
except ImportError:  # discovered as tests.test_edge_cases from repo root
    from tests.test_br_coverage import item, make_order  # noqa: E402


class TestEdgeCases(unittest.TestCase):
    def setUp(self):
        self.calculator = PricingCalculator()

    def test_edge_zero_quantity(self):
        """A zero-quantity line amounts to 0.00 and never dominates VAT."""
        order = make_order(
            [item("FD-2", "food", 2, 30.00), item("HW-0", "hardware", 0, 999.00)]
        )
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.lines[1].amount.to_float(), 0.0)
        self.assertEqual(quote.vat.to_float(), 3.3)

    def test_edge_accented_names_utf8(self):
        """Accented customer names survive parsing unchanged."""
        order = Order.from_dict(
            {
                "order_id": "ORD-U",
                "created_at": "2024-01-03",
                "postal_code": "69001",
                "customer": {"id": "C9", "name": "José Müller Ñoño", "vip": False},
                "items": [item("FD-2", "food", 2, 30.00)],
                "shipping": {"country": "FR"},
            }
        )
        self.assertEqual(order.customer.name, "José Müller Ñoño")
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.total.to_float(), 73.2)

    def test_edge_large_decimal_precision(self):
        """Large amounts stay exact to the cent (no float drift)."""
        order = make_order([item("HW-BIG", "hardware", 7, 33333.33)])
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.subtotal.to_float(), 233333.31)

    def test_edge_invalid_date_loses_weekday_discount(self):
        """Legacy parity: an unparsable date means no Tuesday discount."""
        order = make_order(
            [item("HW-1", "hardware", 1, 100.00)],
            created_at="not-a-date",
            postal_code="59100",
        )
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.discount.to_float(), 0.0)


if __name__ == "__main__":
    unittest.main()
