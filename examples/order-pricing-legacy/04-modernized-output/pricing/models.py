"""Input models mirroring the legacy JSON order document."""

from __future__ import annotations

from dataclasses import dataclass, field

from .money import Money


@dataclass(frozen=True)
class Customer:
    id: str = ""
    name: str = ""
    vip: bool = False

    @classmethod
    def from_dict(cls, payload: dict) -> "Customer":
        payload = payload or {}
        return cls(
            id=str(payload.get("id", "")),
            name=str(payload.get("name", "")),
            vip=bool(payload.get("vip", False)),
        )


@dataclass(frozen=True)
class LineItem:
    sku: str = ""
    name: str = ""
    category: str = "hardware"
    quantity: object = 0
    unit_price: Money = field(default_factory=Money.zero)

    @classmethod
    def from_dict(cls, payload: dict) -> "LineItem":
        payload = payload or {}
        return cls(
            sku=str(payload.get("sku", "")),
            name=str(payload.get("name", "")),
            category=str(payload.get("category", "hardware")),
            quantity=payload.get("quantity", 0),
            # BR-008: the unit price is rounded before multiplication,
            # exactly as the legacy script did at pricing.py:101.
            unit_price=Money.from_value(payload.get("unit_price", 0)),
        )


@dataclass(frozen=True)
class Order:
    order_id: str = ""
    created_at: str = ""
    postal_code: str = ""
    customer: Customer = field(default_factory=Customer)
    items: tuple = ()
    country: str = "FR"

    @classmethod
    def from_dict(cls, payload: dict) -> "Order":
        payload = payload or {}
        shipping = payload.get("shipping") or {}
        return cls(
            order_id=str(payload.get("order_id", "")),
            created_at=str(payload.get("created_at") or ""),
            postal_code=str(payload.get("postal_code") or ""),
            customer=Customer.from_dict(payload.get("customer") or {}),
            items=tuple(LineItem.from_dict(item) for item in (payload.get("items") or [])),
            country=str(shipping.get("country", "FR") or "FR"),
        )
