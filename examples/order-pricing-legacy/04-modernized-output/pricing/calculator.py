"""Pricing calculation, one method per business rule family.

Each rule carries its BR identifier so coverage tests can trace back
to `BUSINESS-RULES-CATALOG.md`. Behaviour matches the legacy script
`00-legacy-source/pricing.py` exactly on every fixture.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from decimal import Decimal

from .money import Money
from .models import Order

VAT_RATES = {
    "hardware": Decimal("0.20"),
    "food": Decimal("0.055"),
    "books": Decimal("0.0"),
}
BELGIUM_HARDWARE_VAT = Decimal("0.21")
TUESDAY_DISCOUNT_RATE = Decimal("0.03")
LOYALTY_CAP_RATE = Decimal("0.005")
LOYALTY_THRESHOLD = Money.from_value("100000.00")
FREE_SHIPPING_THRESHOLD = Money.from_value("500.00")
CORSICA_SHIPPING = Money.from_value("15.00")
STANDARD_SHIPPING = Money.from_value("9.90")


@dataclass(frozen=True)
class QuoteLine:
    sku: str
    amount: Money


@dataclass(frozen=True)
class Quote:
    order_id: str
    subtotal: Money
    discount: Money
    shipping: Money
    vat: Money
    total: Money
    lines: tuple


def _weekday(date_text: str):
    """Weekday (Monday=0) or None for an unparsable date.

    Preserves the legacy silent fallback: an invalid date simply
    loses weekday-dependent discounts.
    """
    try:
        return datetime.datetime.strptime(date_text, "%Y-%m-%d").weekday()
    except (TypeError, ValueError):
        return None


def _dominant_category(items, amounts):
    """BR-004: category of the line with the largest absolute amount.

    Ties keep the first line, following legacy loop order.
    """
    best_index = 0
    best_amount = None
    for index, amount in enumerate(amounts):
        if best_amount is None or abs(amount) > best_amount:
            best_amount = abs(amount)
            best_index = index
    return items[best_index].category


class PricingCalculator:
    """Computes a Quote for an Order. Stateless and thread-safe."""

    def calculate(self, order: Order) -> Quote:
        lines = []
        amounts = []
        for item in order.items:
            # BR-008 was applied when the LineItem was built: the unit
            # price is already rounded to cents here.
            amount = item.unit_price * item.quantity
            amounts.append(amount)
            lines.append(QuoteLine(sku=item.sku, amount=amount))

        subtotal = Money.zero()
        for amount in amounts:
            subtotal = subtotal + amount

        discount = self._discount(order, subtotal)
        taxable_base = subtotal - discount
        shipping = self._shipping(order, subtotal)
        vat = self._vat(order, amounts, taxable_base)
        total = subtotal - discount + shipping + vat
        return Quote(
            order_id=order.order_id,
            subtotal=subtotal,
            discount=discount,
            shipping=shipping,
            vat=vat,
            total=total,
            lines=tuple(lines),
        )

    def _discount(self, order: Order, subtotal: Money) -> Money:
        discount = Money.zero()
        # BR-001: Tuesday + department 59.
        if _weekday(order.created_at) == 1 and order.postal_code.startswith("59"):
            discount = discount + subtotal * TUESDAY_DISCOUNT_RATE
        # BR-006 / QUIRK-002: loyalty cap above the threshold.
        if subtotal > LOYALTY_THRESHOLD:
            discount = discount + subtotal * LOYALTY_CAP_RATE
        return discount

    def _shipping(self, order: Order, subtotal: Money) -> Money:
        # BR-003: Corsica never ships free.
        if order.postal_code.startswith("20"):
            return CORSICA_SHIPPING
        if subtotal > FREE_SHIPPING_THRESHOLD:
            return Money.zero()
        return STANDARD_SHIPPING

    def _vat(self, order: Order, amounts, taxable_base: Money) -> Money:
        if order.items:
            category = _dominant_category(order.items, amounts)
        else:
            category = "hardware"
        # BR-007 / QUIRK-003: Belgian hardware override.
        if order.country == "BE" and category == "hardware":
            rate = BELGIUM_HARDWARE_VAT
        else:
            rate = VAT_RATES.get(category, Decimal("0.20"))
        # BR-005 / QUIRK-001: credit orders negate the VAT amount.
        if taxable_base < Money.zero():
            return -(abs(taxable_base) * rate)
        return taxable_base * rate
