"""Unit tests for pure server-side pricing calculations (targeting 100% coverage)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.pricing import OrderPricing, calculate_order_pricing, format_cents


def test_calculate_order_pricing_quantity_one_charges_shipping() -> None:
    result = calculate_order_pricing(1, 12900)
    assert isinstance(result, OrderPricing)
    assert result.quantity == 1
    assert result.unit_price_cents == 12900
    assert result.subtotal_cents == 12900
    assert result.shipping_cents == 900
    assert result.tax_cents == 1032  # 12900 * 0.08 = 1032
    assert result.total_cents == 14832
    assert result.currency == "USD"
    assert isinstance(result.total_cents, int)


def test_calculate_order_pricing_max_quantity_free_shipping() -> None:
    result = calculate_order_pricing(10, 12900)
    assert result.quantity == 10
    assert result.subtotal_cents == 129000
    assert result.shipping_cents == 0
    assert result.tax_cents == 10320
    assert result.total_cents == 139320


def test_shipping_threshold_boundary() -> None:
    below = calculate_order_pricing(
        1, 14999, shipping_flat_cents=900, free_shipping_threshold_cents=15000
    )
    assert below.shipping_cents == 900

    exact = calculate_order_pricing(
        1, 15000, shipping_flat_cents=900, free_shipping_threshold_cents=15000
    )
    assert exact.shipping_cents == 0


def test_tax_rounding_half_up_in_integer_cents() -> None:
    # 25 cents * 0.02 = 0.50 -> rounds half-up to 1 cent
    half_up = calculate_order_pricing(
        1,
        25,
        shipping_flat_cents=0,
        free_shipping_threshold_cents=0,
        tax_rate=Decimal("0.02"),
    )
    assert half_up.tax_cents == 1

    # 106 cents * 0.08 = 8.48 -> rounds to 8 cents
    round_down = calculate_order_pricing(
        1,
        106,
        shipping_flat_cents=0,
        free_shipping_threshold_cents=0,
        tax_rate=Decimal("0.08"),
    )
    assert round_down.tax_cents == 8


@pytest.mark.parametrize("bad_qty", [0, -1, 11, True, False, "1", 1.5, None])
def test_calculate_order_pricing_rejects_invalid_quantity(bad_qty: object) -> None:
    with pytest.raises(ValueError):
        calculate_order_pricing(bad_qty, 12900)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_price", [-1, True, False, "12900", 129.0])
def test_calculate_order_pricing_rejects_invalid_unit_price(bad_price: object) -> None:
    with pytest.raises(ValueError):
        calculate_order_pricing(1, bad_price)  # type: ignore[arg-type]


def test_format_cents() -> None:
    assert format_cents(12900, "USD") == "$129.00"
    assert format_cents(129000, "USD") == "$1,290.00"
    assert format_cents(505, "EUR") == "EUR 5.05"
