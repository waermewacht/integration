"""Costs, savings against a gas boiler and CO₂ from the prices of the options."""

from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.waermewacht.const import DOMAIN

from .conftest import (
    ACTIVITY,
    COMPRESSOR,
    ELEC_DHW,
    ENERGY,
    HEAT_DHW,
    entry_data,
)
from .test_init import START, entity_id, set_counters, tick, value


async def setup(hass: HomeAssistant, options: dict) -> MockConfigEntry:
    await hass.config.async_set_time_zone("Europe/Berlin")
    set_counters(hass, 1000.0, 300.0)
    hass.states.async_set(HEAT_DHW, "500.0", ENERGY)
    hass.states.async_set(ELEC_DHW, "200.0", ENERGY)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    entry = MockConfigEntry(
        domain=DOMAIN, title="WP", data=entry_data(), options=options
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.freeze_time(START)
async def test_costs_and_gas_comparison(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    # Prices in ct/kWh as entered; no gas base price (optional).
    entry = await setup(hass, {"electricity_price": 30.0, "gas_price": 10.0})
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 30)
    set_counters(hass, 1010.0, 302.5)  # 10 kWh heat for 2.5 kWh electricity
    await tick(hass, freezer, 1)

    # 2.5 kWh x 0.30 €/kWh = 0.75 €, in steps of 10 cents (write load).
    assert value(hass, entry, "cost_month") == pytest.approx(0.8)
    assert value(hass, entry, "cost_season") == pytest.approx(0.8)
    assert value(hass, entry, "heat_cost_season") == pytest.approx(0.075)
    # Gas: 10 kWh / 0.87 = 11.49 kWh x 0.10 € = 1.15 €; saving 0.40 €,
    # shown in whole euros.
    assert value(hass, entry, "gas_savings_season") == 0
    season = hass.states.get(entity_id(hass, entry, "cost_season"))
    assert season.attributes["period_start"].startswith("2025-")


@pytest.mark.freeze_time(START)
async def test_comparison_with_an_old_oil_boiler(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    # Oil instead of gas, an old boiler; a gas base price left from before
    # does not count for oil.
    entry = await setup(
        hass,
        {
            "electricity_price": 30.0,
            "oil_price": 100.0,
            "comparison_boiler": "constant_temperature",
            "gas_base_price": 1000.0,
        },
    )
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    # Two hours: 100 kWh in half an hour would be above MAX_POWER_KW, a glitch.
    await tick(hass, freezer, 120)
    set_counters(hass, 1100.0, 325.0)  # 100 kWh heat for 25 kWh electricity
    await tick(hass, freezer, 1)

    # Oil: 100 kWh / 0.70 = 142.9 kWh x (100 € / 1066 kWh) = 13.40 €;
    # heat pump 25 kWh x 0.30 € = 7.50 €; saving 5.90 €, in whole euros.
    assert value(hass, entry, "gas_savings_season") == 6
    state = hass.states.get(entity_id(hass, entry, "gas_savings_season"))
    assert state.attributes["fuel"] == "oil"
    assert state.attributes["boiler_efficiency"] == 0.70
    assert state.attributes["gas_base_cost_eur"] == 0


@pytest.mark.freeze_time(START)
async def test_without_prices_no_cost_sensors(hass: HomeAssistant) -> None:
    entry = await setup(hass, {})
    registry = er.async_get(hass)

    def exists(key: str) -> bool:
        return (
            registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
            is not None
        )

    for key in ("cost_month", "cost_season", "heat_cost_season", "gas_savings_season"):
        assert not exists(key), key


@pytest.mark.freeze_time(START)
async def test_cost_today_and_yesterday_are_disabled_by_default(
    hass: HomeAssistant,
) -> None:
    """Created, but disabled: a disabled entity is never added, so nothing is
    computed or written for it."""
    entry = await setup(hass, {"electricity_price": 30.0})
    registry = er.async_get(hass)
    for key in ("cost_today", "cost_yesterday"):
        found = registry.async_get(entity_id(hass, entry, key))
        assert found is not None
        assert found.disabled_by is er.RegistryEntryDisabler.INTEGRATION, key
        assert hass.states.get(found.entity_id) is None


@pytest.mark.freeze_time(START)
async def test_cost_yesterday_ends_at_midnight(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    set_counters(hass, 1000.0, 300.0)
    hass.states.async_set(HEAT_DHW, "500.0", ENERGY)
    hass.states.async_set(ELEC_DHW, "200.0", ENERGY)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(),
        options={"electricity_price": 30.0},
    )
    entry.add_to_hass(hass)
    # Enabled by the user before (registry entries without disabled_by).
    registry = er.async_get(hass)
    for key in ("cost_today", "cost_yesterday"):
        registry.async_get_or_create(
            "sensor", DOMAIN, f"{entry.entry_id}_{key}", config_entry=entry
        )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 30)
    set_counters(hass, 1010.0, 302.5)  # 2.5 kWh electricity
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    await tick(hass, freezer, 1)
    # Today in steps of 10 cents, as the month.
    assert value(hass, entry, "cost_today") == pytest.approx(0.8)

    # From 07:31 to just after midnight local time.
    await tick(hass, freezer, 16 * 60 + 30)
    # Yesterday to the cent: 2.5 kWh x 0.30 €/kWh.
    assert value(hass, entry, "cost_yesterday") == pytest.approx(0.75)
    assert value(hass, entry, "cost_today") == pytest.approx(0.0)
    attributes = hass.states.get(entity_id(hass, entry, "cost_yesterday")).attributes
    # Local midnight of 15.01., stored in UTC.
    assert attributes["period_start"] == "2026-01-14T23:00:00+00:00"
