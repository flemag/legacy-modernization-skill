"""One named test per business rule (BR-001 to BR-008).

Test names are the traceability contract with
`02-generated-audit/BUSINESS-RULES-CATALOG.md`.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pricing.calculator import PricingCalculator  # noqa: E402
from pricing.models import Order  # noqa: E402


def make_order(items, created_at="2024-01-03", postal_code="75001", country="FR"):
    return Order.from_dict(
        {
            "order_id": "ORD-TEST",
            "created_at": created_at,
            "postal_code": postal_code,
            "customer": {"id": "C1", "name": "Test", "vip": False},
            "items": items,
            "shipping": {"country": country},
        }
    )


def item(sku, category, quantity, unit_price):
    return {
        "sku": sku,
        "name": sku,
        "category": category,
        "quantity": quantity,
        "unit_price": unit_price,
    }


class TestBusinessRules(unittest.TestCase):
    def setUp(self):
        self.calculator = PricingCalculator()

    def test_br_001_tuesday_59_discount(self):
        """BR-001: Tuesday plus postal prefix 59 grants 3 percent."""
        order = make_order(
            [item("HW-1", "hardware", 1, 100.00)],
            created_at="2024-01-02",
            postal_code="59100",
        )
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.discount.to_float(), 3.0)
        other = make_order(
            [item("HW-1", "hardware", 1, 100.00)],
            created_at="2024-01-02",
            postal_code="75001",
        )
        self.assertEqual(self.calculator.calculate(other).discount.to_float(), 0.0)

    def test_br_002_round_half_to_even(self):
        """BR-002: 1.125 rounds half-even to 1.12, 1.135 to 1.14."""
        from pricing.money import Money

        self.assertEqual(Money.from_value(1.125).to_float(), 1.12)
        self.assertEqual(Money.from_value(1.135).to_float(), 1.14)
        self.assertEqual(Money.from_value("2.675").to_float(), 2.68)

    def test_br_003_corsica_never_free(self):
        """BR-003: Corsica pays 15.00 even above the free threshold."""
        order = make_order(
            [item("HW-2", "hardware", 1, 600.00)], postal_code="20000"
        )
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.shipping.to_float(), 15.0)
        boundary = make_order([item("HW-3", "hardware", 1, 500.00)])
        self.assertEqual(
            self.calculator.calculate(boundary).shipping.to_float(), 9.9
        )

    def test_br_004_mixed_cart_dominant_category(self):
        """BR-004: the largest line sets one VAT rate for the order."""
        order = make_order(
            [
                item("FD-1", "food", 1, 20.00),
                item("HW-9", "hardware", 1, 200.00),
            ]
        )
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.vat.to_float(), 44.0)
        food = make_order([item("FD-1", "food", 4, 25.00)])
        self.assertEqual(self.calculator.calculate(food).vat.to_float(), 5.5)

    def test_br_005_credit_line_negates_vat(self):
        """BR-005 / QUIRK-001: credit orders negate amount and VAT."""
        order = make_order([item("HW-1", "hardware", -2, 50.00)])
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.subtotal.to_float(), -100.0)
        self.assertEqual(quote.vat.to_float(), -20.0)
        self.assertEqual(quote.total.to_float(), -110.1)

    def test_br_006_loyalty_cap(self):
        """BR-006 / QUIRK-002: above 100000.00 an extra 0.5 percent applies."""
        order = make_order([item("HW-BIG", "hardware", 1, 100001.00)])
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.discount.to_float(), 500.0)
        self.assertEqual(quote.total.to_float(), 119401.2)

    def test_br_007_belgian_vat(self):
        """BR-007 / QUIRK-003: Belgian dominant hardware pays 21 percent."""
        order = make_order(
            [item("HW-1", "hardware", 1, 100.00)], postal_code="1000", country="BE"
        )
        quote = self.calculator.calculate(order)
        self.assertEqual(quote.vat.to_float(), 21.0)

    def test_br_008_unit_price_rounding(self):
        """BR-008: unit price rounds before multiplication by quantity."""
        order = make_order([item("HW-3D", "hardware", 3, 10.005)])
        quote = self.calculator.calculate(order)
        # Legacy: round(10.005) half-even = 10.00, times 3 = 30.00.
        self.assertEqual(quote.lines[0].amount.to_float(), 30.0)
        self.assertEqual(quote.subtotal.to_float(), 30.0)


if __name__ == "__main__":
    unittest.main()
