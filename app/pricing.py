"""Server-authoritative pricing calculation in integer cents and Decimal.

Never uses floating-point arithmetic for currency so rounding stays exact.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.config import (
    CURRENCY,
    FREE_SHIPPING_THRESHOLD_CENTS,
    ORDER_MAX_QUANTITY,
    ORDER_MIN_QUANTITY,
    SHIPPING_FLAT_CENTS,
    TAX_RATE,
)


@dataclass(frozen=True, slots=True)
class OrderPricing:
    """Immutable itemized price breakdown for an order."""

    quantity: int
    unit_price_cents: int
    subtotal_cents: int
    shipping_cents: int
    tax_cents: int
    total_cents: int
    currency: str


def calculate_order_pricing(
    quantity: int,
    unit_price_cents: int,
    *,
    shipping_flat_cents: int = SHIPPING_FLAT_CENTS,
    free_shipping_threshold_cents: int = FREE_SHIPPING_THRESHOLD_CENTS,
    tax_rate: Decimal = TAX_RATE,
    currency: str = CURRENCY,
    min_quantity: int = ORDER_MIN_QUANTITY,
    max_quantity: int = ORDER_MAX_QUANTITY,
) -> OrderPricing:
    """Compute subtotal, shipping, tax, and total from trusted server inputs."""
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise ValueError("Quantity must be an integer.")
    if not (min_quantity <= quantity <= max_quantity):
        raise ValueError(f"Quantity must be between {min_quantity} and {max_quantity}.")

    if not isinstance(unit_price_cents, int) or isinstance(unit_price_cents, bool):
        raise ValueError("Unit price must be an integer amount in cents.")
    if unit_price_cents < 0:
        raise ValueError("Unit price cannot be negative.")

    subtotal_cents = quantity * unit_price_cents
    shipping_cents = 0 if subtotal_cents >= free_shipping_threshold_cents else shipping_flat_cents

    # Round half-up to the nearest integer cent using Decimal to avoid binary float drift.
    tax_cents = int(
        (Decimal(subtotal_cents) * tax_rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )
    total_cents = subtotal_cents + shipping_cents + tax_cents

    return OrderPricing(
        quantity=quantity,
        unit_price_cents=unit_price_cents,
        subtotal_cents=subtotal_cents,
        shipping_cents=shipping_cents,
        tax_cents=tax_cents,
        total_cents=total_cents,
        currency=currency,
    )


def format_cents(amount_cents: int, currency: str = CURRENCY) -> str:
    """Format an integer cent amount as a human-readable currency string."""
    dollars, cents = divmod(amount_cents, 100)
    if currency == "USD":
        return f"${dollars:,}.{cents:02d}"
    return f"{currency} {dollars:,}.{cents:02d}"
