"""Money value object.

Amounts are `decimal.Decimal` quantized to cents with half-even
rounding (BR-002). Construction from floats goes through the decimal
string form, which reproduces the legacy `_r2` helper bit for bit on
2-decimal values while keeping arithmetic exact afterwards.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _to_decimal(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("boolean is not a monetary amount")
    if isinstance(value, int):
        return Decimal(value)
    return Decimal(str(value))


@dataclass(frozen=True)
class Money:
    """An amount of money, always quantized to cents (BR-002)."""

    amount: Decimal = ZERO

    def __post_init__(self):
        object.__setattr__(
            self, "amount", _to_decimal(self.amount).quantize(CENT, rounding=ROUND_HALF_EVEN)
        )

    @classmethod
    def from_value(cls, value) -> "Money":
        """Build from int, float, str or Decimal, rounding to cents (BR-002)."""
        return cls(_to_decimal(value))

    @classmethod
    def zero(cls) -> "Money":
        return cls(ZERO)

    def __add__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.amount + other.amount)

    def __sub__(self, other: "Money") -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.amount - other.amount)

    def __neg__(self) -> "Money":
        return Money(-self.amount)

    def __abs__(self) -> "Money":
        return Money(abs(self.amount))

    def __mul__(self, scalar) -> "Money":
        return Money(self.amount * _to_decimal(scalar))

    __rmul__ = __mul__

    def __eq__(self, other) -> bool:
        if isinstance(other, Money):
            return self.amount == other.amount
        if isinstance(other, (int, float, Decimal)) and not isinstance(other, bool):
            return self.amount == _to_decimal(other)
        return NotImplemented

    def __lt__(self, other: "Money") -> bool:
        return self.amount < other.amount

    def __le__(self, other: "Money") -> bool:
        return self.amount <= other.amount

    def __gt__(self, other: "Money") -> bool:
        return self.amount > other.amount

    def __ge__(self, other: "Money") -> bool:
        return self.amount >= other.amount

    def __hash__(self) -> int:
        return hash(self.amount)

    def __repr__(self) -> str:
        return "Money('{}')".format(self.amount)

    def to_float(self) -> float:
        """JSON-friendly float. Inputs are cent-quantized Decimals, so
        the float form round-trips through the legacy string rounding."""
        return float(self.amount)
