"""The heat pump against the old boiler: gas or oil, and the boiler type.

All prices and energies are made up.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.waermewacht.config_flow import gas_and_oil
from custom_components.waermewacht.const import (
    CONF_COMPARISON_BOILER,
    CONF_COMPARISON_EFFICIENCY,
    CONF_GAS_PRICE,
    CONF_OIL_PRICE,
    CONF_PRICE_CHANGES,
)
from custom_components.waermewacht.costs import compare_with_gas
from custom_components.waermewacht.dated import Dated, dated, is_set
from custom_components.waermewacht.energy import Totals
from custom_components.waermewacht.oil import (
    OIL_PRICE_SCALE,
    comparison_efficiency,
)
from custom_components.waermewacht.summary import comparison_text

BERLIN = ZoneInfo("Europe/Berlin")
T0 = datetime(2026, 1, 10, 0, tzinfo=UTC)


def test_boiler_type_gives_the_efficiency() -> None:
    assert comparison_efficiency(None, None) == 0.87
    assert comparison_efficiency("condensing", None) == 0.87
    assert comparison_efficiency("low_temperature", None) == 0.79
    assert comparison_efficiency("constant_temperature", None) == 0.70
    # A level wins over an own value left in the field.
    assert comparison_efficiency("low_temperature", 0.6) == 0.79


def test_own_efficiency_of_the_old_boiler() -> None:
    assert comparison_efficiency("custom", 0.62) == 0.62
    # No type but a value: the value, as in the oil boiler's form.
    assert comparison_efficiency(None, 0.62) == 0.62
    # The form refuses "custom" without a value; should it slip through:
    # condensing, the default.
    assert comparison_efficiency("custom", None) == 0.87


def test_oil_price_per_100_litres_in_euro_per_kwh() -> None:
    # 95 € per 100 l at 10.66 kWh per litre: about 8.9 ct/kWh.
    per_kwh = 95 * OIL_PRICE_SCALE
    assert per_kwh == pytest.approx(0.0891, abs=1e-4)
    price = dated(
        {CONF_OIL_PRICE: 95.0},
        CONF_OIL_PRICE,
        CONF_PRICE_CHANGES,
        BERLIN,
        OIL_PRICE_SCALE,
    )
    assert price == pytest.approx(0.0891, abs=1e-4)


def test_old_oil_boiler_costs_more_for_the_same_heat() -> None:
    hours = {T0: Totals({"heat_heating": 100.0, "elec_heating": 25.0})}
    end = T0 + timedelta(hours=1)
    oil = 100 * OIL_PRICE_SCALE  # 100 € per 100 l

    def savings(efficiency: float) -> float:
        result = compare_with_gas(
            hours,
            T0,
            end,
            BERLIN,
            electricity_price=0.30,
            gas_price=oil,
            boiler_efficiency=efficiency,
        )
        assert result.savings_eur is not None
        return result.savings_eur

    # Heat pump 25 kWh x 0.30 = 7.50 €. Oil: 100 kWh / η x 0.0938 €/kWh.
    assert savings(0.87) == pytest.approx(100 / 0.87 * oil - 7.5)
    assert savings(0.70) == pytest.approx(100 / 0.70 * oil - 7.5)
    assert savings(0.70) > savings(0.79) > savings(0.87)


def test_a_price_is_set_from_the_start_or_by_a_change() -> None:
    assert not is_set(None)
    assert is_set(0.1)
    assert is_set(Dated(None, ((T0, 0.1),)))
    assert not is_set(Dated(None, ((T0, None),)))


def test_gas_and_oil_together_are_refused() -> None:
    assert not gas_and_oil({CONF_GAS_PRICE: 12.0})
    assert not gas_and_oil({CONF_OIL_PRICE: 95.0})
    assert gas_and_oil({CONF_GAS_PRICE: 12.0, CONF_OIL_PRICE: 95.0})
    # Also when one of them only comes with a price change.
    assert gas_and_oil(
        {
            CONF_OIL_PRICE: 95.0,
            CONF_PRICE_CHANGES: [{"from": "2026-01-01", CONF_GAS_PRICE: 13.0}],
        }
    )
    assert not gas_and_oil(
        {
            CONF_OIL_PRICE: 95.0,
            CONF_PRICE_CHANGES: [{"from": "2026-01-01", CONF_OIL_PRICE: 99.0}],
        }
    )


def test_overview_names_the_old_boiler() -> None:
    assert comparison_text({}, 1) is None
    assert comparison_text({CONF_GAS_PRICE: 12.5}, 1) == (
        "Gas, 12,5 ct/kWh, Brennwertkessel"
    )
    assert comparison_text(
        {CONF_OIL_PRICE: 95.0, CONF_COMPARISON_BOILER: "low_temperature"}, 1
    ) == ("Öl, 95 €/100 l, Niedertemperaturkessel")
    assert comparison_text(
        {CONF_OIL_PRICE: 95.0, CONF_COMPARISON_BOILER: "constant_temperature"}, 0
    ) == ("oil, 95 €/100 l, constant temperature boiler")
    assert comparison_text(
        {
            CONF_OIL_PRICE: 95.0,
            CONF_COMPARISON_BOILER: "custom",
            CONF_COMPARISON_EFFICIENCY: 0.62,
        },
        1,
    ) == ("Öl, 95 €/100 l, Nutzungsgrad 0,62")
