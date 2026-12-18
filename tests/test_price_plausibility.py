"""Prices that look like another unit (issue #24): the form asks back.

All prices are made up.
"""

from __future__ import annotations

import pytest

from custom_components.waermewacht.config_flow import implausible_price
from custom_components.waermewacht.const import (
    CONF_ELECTRICITY_PRICE,
    CONF_GAS_PRICE,
    CONF_OIL_PRICE,
)


@pytest.mark.parametrize(
    "values",
    [
        {},
        {CONF_ELECTRICITY_PRICE: 30.0, CONF_GAS_PRICE: 10.0},
        {CONF_OIL_PRICE: 105.0},
        # Zero stays allowed (free electricity), empty fields are unset.
        {CONF_ELECTRICITY_PRICE: 0.0, CONF_GAS_PRICE: None, CONF_OIL_PRICE: ""},
        # The bounds themselves.
        {CONF_ELECTRICITY_PRICE: 1.0, CONF_GAS_PRICE: 30.0, CONF_OIL_PRICE: 250.0},
        {CONF_ELECTRICITY_PRICE: 80.0, CONF_GAS_PRICE: 1.0, CONF_OIL_PRICE: 20.0},
    ],
)
def test_plausible_prices_pass(values: dict) -> None:
    assert implausible_price(values, "de") is None


def test_euros_typed_as_cents_are_caught() -> None:
    """€0.157 and €0.048 per kWh entered as 157 and 48 ct/kWh: the issue's
    case."""
    assert implausible_price({CONF_ELECTRICITY_PRICE: 157.0}, "en") == (
        "electricity_price_unit",
        {"value": "157", "euro": "1.57"},
    )
    assert implausible_price({CONF_GAS_PRICE: 48.0}, "de") == (
        "gas_price_unit",
        {"value": "48", "euro": "0,48"},
    )


def test_euros_in_the_cent_field_are_caught() -> None:
    assert implausible_price({CONF_ELECTRICITY_PRICE: 0.157}, "de") == (
        "electricity_price_unit",
        {"value": "0,157", "euro": "0,00157"},
    )
    assert implausible_price({CONF_GAS_PRICE: 0.048}, "en") == (
        "gas_price_unit",
        {"value": "0.048", "euro": "0.00048"},
    )


def test_oil_per_litre_instead_of_per_100_litres() -> None:
    assert implausible_price({CONF_OIL_PRICE: 1.05}, "de") == (
        "oil_price_unit",
        {"value": "1,05", "euro": "0,0105"},
    )
    assert implausible_price({CONF_OIL_PRICE: 1050.0}, "en") == (
        "oil_price_unit",
        {"value": "1050", "euro": "10.5"},
    )


def test_the_first_field_is_named() -> None:
    """Several implausible prices: the electricity price first."""
    key, _ = implausible_price(
        {CONF_ELECTRICITY_PRICE: 157.0, CONF_GAS_PRICE: 0.048}, "en"
    )
    assert key == "electricity_price_unit"
