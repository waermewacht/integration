"""Backup heater behind the heat meter (issue #25): the check box in the
options and the heater's heat in a live hot water charge."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, section
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.waermewacht.const import DOMAIN
from custom_components.waermewacht.energy import Kind
from custom_components.waermewacht.model import Mode

from .conftest import (
    ACTIVITY,
    COMPRESSOR,
    ELEC_DHW,
    ENERGY,
    ENTITIES,
    FLOW,
    HEAT_DHW,
    HEAT_HEATING,
    RETURN,
    TEMPERATURE,
    entry_data,
)
from .test_init import set_counters, tick

# 15.01.2026 07:00:30 CET.
START = datetime(2026, 1, 15, 6, 0, 30, tzinfo=UTC)
AUX_DHW = "sensor.boiler_dhw_auxelecheatnrgcons"
WITH_AUX = {**ENTITIES, "aux_dhw": AUX_DHW}


def limits_fields(result: dict) -> list[str]:
    schema = result["data_schema"].schema
    limits = next(v for k, v in schema.items() if str(k) == "limits")
    assert isinstance(limits, section)
    return [str(k) for k in limits.schema.schema]


async def test_check_box_only_with_a_heater_meter(hass: HomeAssistant) -> None:
    plain = MockConfigEntry(domain=DOMAIN, title="WP", data=entry_data())
    plain.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(plain.entry_id)
    assert "add_aux_heat" not in limits_fields(result)

    entry = MockConfigEntry(
        domain=DOMAIN, title="WP 2", data=entry_data(entities=WITH_AUX)
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "add_aux_heat" in limits_fields(result)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "electricity_price": 30.0,
            "design_outdoor_temp": -12.0,
            "limits": {"add_aux_heat": True},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["add_aux_heat"] is True

    # Off again: not stored at all.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "electricity_price": 30.0,
            "design_outdoor_temp": -12.0,
            "limits": {"add_aux_heat": False},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert "add_aux_heat" not in entry.options


async def test_no_check_box_when_the_template_adds_the_heat(
    hass: HomeAssistant,
) -> None:
    """myVAILLANT: the heat pump's heat leaves the heater out, the template
    adds it (heat_excludes_aux) while every heat meter is mypyllant's; with a
    heat meter of one's own the check box decides again."""
    own = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(template="mypyllant", entities=WITH_AUX),
    )
    own.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(own.entry_id)
    assert "add_aux_heat" in limits_fields(result)
    summary = result["description_placeholders"]["summary"]
    assert "its heat added" not in summary
    assert "**Backup heater:** its electricity counts, its heat does not." in summary

    registry = er.async_get(hass)
    for entity_id in (HEAT_HEATING, HEAT_DHW):
        object_id = entity_id.split(".", 1)[1]
        registry.async_get_or_create(
            "sensor", "mypyllant", f"x_{object_id}", suggested_object_id=object_id
        )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP 2",
        data=entry_data(template="mypyllant", entities=WITH_AUX),
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "add_aux_heat" not in limits_fields(result)
    summary = result["description_placeholders"]["summary"]
    assert "its heat added" in summary
    assert "**Backup heater:**" not in summary


async def setup(hass: HomeAssistant, add_aux_heat: bool) -> MockConfigEntry:
    await hass.config.async_set_time_zone("Europe/Berlin")
    set_counters(hass, 1000.5, 300.5)
    hass.states.async_set(HEAT_DHW, "500.5", ENERGY)
    hass.states.async_set(ELEC_DHW, "200.5", ENERGY)
    hass.states.async_set(AUX_DHW, "10.09", ENERGY)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    hass.states.async_set(FLOW, "28.0", TEMPERATURE)
    hass.states.async_set(RETURN, "24.0", TEMPERATURE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(entities=WITH_AUX),
        options={"add_aux_heat": True} if add_aux_heat else {},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.parametrize("add_aux_heat", [False, True])
@pytest.mark.freeze_time(START)
async def test_heater_heat_in_a_charge(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, add_aux_heat: bool
) -> None:
    entry = await setup(hass, add_aux_heat)
    runtime = entry.runtime_data
    assert runtime.aux_heat is add_aux_heat

    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Warmwasser")
    await tick(hass, freezer, 1)
    hass.states.async_set(HEAT_DHW, "502.5", ENERGY)
    hass.states.async_set(ELEC_DHW, "201.1", ENERGY)
    hass.states.async_set(AUX_DHW, "10.29", ENERGY)
    await tick(hass, freezer, 20)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    await tick(hass, freezer, 10)

    heat = 2.2 if add_aux_heat else 2.0
    assert runtime.totals.get(Kind.AUX, Mode.DHW) == pytest.approx(0.2)
    assert runtime.totals.get(Kind.HEAT, Mode.DHW) == pytest.approx(heat)
    assert runtime.charges[0].heat_kwh == pytest.approx(heat)
    assert runtime.charges[0].aux_kwh == pytest.approx(0.2)
    # The look-back marks the option: switching it computes that again.
    assert ("add_aux_heat" in runtime._energy_entities()) is add_aux_heat
