"""Health check: repair issues for stuck counters and unreachable sources,
the problem sensors with their reason, the restart button and the diary."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.waermewacht.const import DOMAIN
from custom_components.waermewacht.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.waermewacht.energy import Kind
from custom_components.waermewacht.model import Mode

from .conftest import (
    ACTIVITY,
    COMPRESSOR,
    ELEC_DHW,
    ELEC_HEATING,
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
OUTDOOR = "sensor.boiler_outdoortemp"
AUX = "sensor.boiler_nrgsuppheating"


async def setup(hass: HomeAssistant, **entities: str) -> MockConfigEntry:
    await hass.config.async_set_time_zone("Europe/Berlin")
    # Decimal counters: a standstill counts after one hour of running.
    set_counters(hass, 1000.5, 300.5)
    hass.states.async_set(HEAT_DHW, "500.5", ENERGY)
    hass.states.async_set(ELEC_DHW, "200.5", ENERGY)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    hass.states.async_set(FLOW, "28.0", TEMPERATURE)
    hass.states.async_set(RETURN, "24.0", TEMPERATURE)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    hass.states.async_set(AUX, "12.0", ENERGY)
    entry = MockConfigEntry(
        domain=DOMAIN, title="WP", data=entry_data(entities={**ENTITIES, **entities})
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def entity_id(hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str):
    return er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{entry.entry_id}_{key}"
    )


def issue(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> ir.IssueEntry:
    return ir.async_get(hass).async_get_issue(DOMAIN, f"{entry.entry_id}_{key}")


@pytest.mark.freeze_time(START)
async def test_counter_standing_still_while_running(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await setup(hass)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 11)  # grace time over, the clock starts
    await tick(hass, freezer, 30)
    assert issue(hass, entry, "counter_stuck") is None
    await tick(hass, freezer, 31)
    found = issue(hass, entry, "counter_stuck")
    assert found is not None
    assert set(found.translation_placeholders["entities"].split(", ")) == {
        HEAT_HEATING,
        ELEC_HEATING,
    }
    # Only the heat rises: the electricity meter still stands still.
    hass.states.async_set(HEAT_HEATING, "1001.5", ENERGY)
    await tick(hass, freezer, 1)
    assert issue(hass, entry, "counter_stuck").translation_placeholders["entities"] == (
        ELEC_HEATING
    )
    hass.states.async_set(ELEC_HEATING, "300.8", ENERGY)
    await tick(hass, freezer, 1)
    assert issue(hass, entry, "counter_stuck") is None


@pytest.mark.freeze_time(START)
async def test_slow_counter_learns_its_gap(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A source that updates its electricity counter only every 2 hours
    (Luxtronik, GitHub #11): once its usual gap is known, 2 hours without a
    rise are normal, 6 hours are not."""
    entry = await setup(hass)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 11)
    heat, elec = 1000.5, 300.5

    async def run(minutes: int) -> None:
        nonlocal heat
        for _ in range(minutes // 10):  # the heat rises every 10 minutes
            heat += 0.3
            hass.states.async_set(HEAT_HEATING, f"{heat:.2f}", ENERGY)
            await tick(hass, freezer, 10)

    for step in range(3):
        await run(120)
        if step == 0:
            # Not learned yet: after an hour the counter counts as stuck.
            found = issue(hass, entry, "counter_stuck")
            assert found.translation_placeholders["entities"] == ELEC_HEATING
        else:
            assert issue(hass, entry, "counter_stuck") is None
        elec += 1.1
        hass.states.async_set(ELEC_HEATING, f"{elec:.2f}", ENERGY)
        await tick(hass, freezer, 1)
        assert issue(hass, entry, "counter_stuck") is None
    await run(350)
    assert issue(hass, entry, "counter_stuck") is None
    await run(10)
    found = issue(hass, entry, "counter_stuck")
    assert found.translation_placeholders["entities"] == ELEC_HEATING


@pytest.mark.freeze_time(START)
async def test_no_standstill_while_the_compressor_is_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await setup(hass)
    await tick(hass, freezer, 11)
    await tick(hass, freezer, 240)
    assert issue(hass, entry, "counter_stuck") is None


@pytest.mark.freeze_time(START)
async def test_source_unavailable_for_an_hour(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await setup(hass)
    hass.states.async_set(FLOW, "unavailable")
    await tick(hass, freezer, 11)
    await tick(hass, freezer, 40)
    assert issue(hass, entry, "source_unavailable") is None
    await tick(hass, freezer, 10)
    found = issue(hass, entry, "source_unavailable")
    assert found is not None
    assert found.translation_placeholders["entities"] == FLOW
    assert found.translation_placeholders["minutes"] == "60"
    hass.states.async_set(FLOW, "29.0", TEMPERATURE)
    await tick(hass, freezer, 1)
    assert issue(hass, entry, "source_unavailable") is None


@pytest.mark.freeze_time(START)
async def test_flow_rate_unavailable_is_no_outage(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """EMS-ESP 3.9 marks the flow unavailable below the measuring range."""
    flow_rate = "sensor.boiler_pc0flow"
    hass.states.async_set(flow_rate, "900", {"unit_of_measurement": "L/h"})
    entry = await setup(hass, flow_rate=flow_rate)
    hass.states.async_set(flow_rate, "unavailable")
    await tick(hass, freezer, 11)
    await tick(hass, freezer, 70)
    assert issue(hass, entry, "source_unavailable") is None


@pytest.mark.freeze_time(START)
async def test_health_sensors_need_outdoor_and_backup_heater(
    hass: HomeAssistant,
) -> None:
    entry = await setup(hass)
    assert entity_id(hass, entry, "binary_sensor", "efficiency_drop") is None
    assert entity_id(hass, entry, "sensor", "efficiency_drop_status") is None

    other = await setup(hass, outdoor_temp=OUTDOOR)
    assert entity_id(hass, other, "binary_sensor", "efficiency_drop")
    assert entity_id(hass, other, "binary_sensor", "aux_mild_weather") is None
    assert entity_id(hass, other, "sensor", "efficiency_drop_status")
    assert entity_id(hass, other, "sensor", "aux_mild_weather_status") is None


@pytest.mark.freeze_time(START)
async def test_pressure_check_only_with_system_pressure(hass: HomeAssistant) -> None:
    """4.16: the check and its status sensor exist with a system pressure;
    without a recorder there is no analysis yet."""
    entry = await setup(hass)
    assert entity_id(hass, entry, "binary_sensor", "pressure_drop") is None
    assert entity_id(hass, entry, "sensor", "pressure_drop_status") is None

    pressure = "sensor.boiler_syspress"
    hass.states.async_set(
        pressure,
        "1.8",
        {"unit_of_measurement": "bar", "device_class": "pressure"},
    )
    other = await setup(hass, system_pressure=pressure)
    state = hass.states.get(entity_id(hass, other, "binary_sensor", "pressure_drop"))
    assert state.state == "unknown"
    assert state.attributes["reason"] == "not_analysed_yet"
    status = entity_id(hass, other, "sensor", "pressure_drop_status")
    assert hass.states.get(status).state == "not_analysed_yet"


@pytest.mark.freeze_time(START)
async def test_unknown_with_reason(hass: HomeAssistant) -> None:
    """Without a recorder there is no analysis: unknown, with the reason."""
    entry = await setup(hass, outdoor_temp=OUTDOOR, aux_heating=AUX)
    drop = entity_id(hass, entry, "binary_sensor", "efficiency_drop")
    aux = entity_id(hass, entry, "binary_sensor", "aux_mild_weather")
    for found in (drop, aux):
        state = hass.states.get(found)
        assert state.state == "unknown"
        assert state.attributes["reason"] == "not_analysed_yet"
    # Whether the heater counted at all (the card leaves the heater checks of
    # a hybrid out while it has not); only on the heater checks.
    assert hass.states.get(aux).attributes["aux_used"] is False
    assert "aux_used" not in hass.states.get(drop).attributes
    entry.runtime_data.totals.add(Kind.AUX, Mode.HEATING, 0.4)
    assert entry.runtime_data.aux_used is True
    # The status sensors say the same in words (translated by HA).
    drop_status = entity_id(hass, entry, "sensor", "efficiency_drop_status")
    for check in ("efficiency_drop", "aux_mild_weather"):
        state = hass.states.get(entity_id(hass, entry, "sensor", f"{check}_status"))
        assert state.state == "not_analysed_yet"
        assert "ok" in state.attributes["options"]
    cycling = entity_id(hass, entry, "sensor", "cycling_problem_status")
    assert hass.states.get(cycling).state == "ok"
    assert hass.states.get(drop_status).state == "not_analysed_yet"
    assert (
        "outside_previous_range" in hass.states.get(drop_status).attributes["options"]
    )


@pytest.mark.freeze_time(START)
async def test_retired_restart_button_is_removed(hass: HomeAssistant) -> None:
    """The button "Restart efficiency comparison" (until 0.6.7) leaves the
    registry at the next setup instead of staying as "no longer provided"."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    entry = MockConfigEntry(domain=DOMAIN, title="WP", data=entry_data())
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "button",
        DOMAIN,
        f"{entry.entry_id}_restart_comparison",
        config_entry=entry,
    )
    assert registry.async_get(old.entity_id) is not None
    set_counters(hass, 1000.5, 300.5)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(old.entity_id) is None
    assert entity_id(hass, entry, "button", "rebuild_history")


@pytest.mark.freeze_time(START)
async def test_diary_entry_at_midnight(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await setup(hass, outdoor_temp=OUTDOOR)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 30)
    set_counters(hass, 1003.5, 301.5)
    hass.states.async_set(COMPRESSOR, "off")
    hass.states.async_set(ACTIVITY, "aus")
    await tick(hass, freezer, 1)
    # From 07:31 to just after midnight local time.
    await tick(hass, freezer, 16 * 60 + 30)
    diary = entry.runtime_data.diary
    assert [d["day"] for d in diary] == ["2026-01-15"]
    assert diary[0]["starts"] == 1
    assert diary[0]["outdoor"] == pytest.approx(3.0)
    assert diary[0]["energy"]["heat_heating"] == pytest.approx(3.0)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["diary_days"] == 1
    assert diagnostics["diary_last"][-1]["day"] == "2026-01-15"
    assert diagnostics["booking"]["day_values"] is False
    assert "heat_heating" in diagnostics["booking"]["counters"]


@pytest.mark.freeze_time(START)
async def test_diagnostics_list_the_source_device_masked(hass: HomeAssistant) -> None:
    """What a new template needs, without serial numbers."""
    source = MockConfigEntry(domain="mqtt")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id,
        identifiers={("mqtt", "boiler")},
        manufacturer="Bosch",
        model="CS6800i",
        serial_number="7736901234567",
    )
    registry = er.async_get(hass)
    for key in ("nrgheat", "meterheat", "gateway_102011489"):
        registry.async_get_or_create(
            "sensor",
            "mqtt",
            f"boiler_{key}",
            suggested_object_id=f"boiler_{key}",
            device_id=device.id,
            config_entry=source,
        )
    hass.states.async_set("sensor.boiler_gateway_102011489", "102011489")
    entry = await setup(hass)
    found = (await async_get_config_entry_diagnostics(hass, entry))["source"]
    assert found["devices"] == [
        {
            "manufacturer": "Bosch",
            "model": "CS6800i",
            "model_id": None,
            "sw_version": None,
            "hw_version": None,
        }
    ]
    ids = {e["unique_id"]: e for e in found["entities"]}
    assert "boiler_nrgheat" in ids and "boiler_meterheat" in ids
    assert "102011489" not in str(found)
    assert "7736901234567" not in str(found)
    masked = next(
        e for e in found["entities"] if e["unique_id"].startswith("boiler_gateway_")
    )
    assert masked["state"] == masked["unique_id"].removeprefix("boiler_gateway_")


@pytest.mark.freeze_time(START)
async def test_flow_and_return_swapped(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await setup(hass)
    hass.states.async_set(FLOW, "24.0", TEMPERATURE)
    hass.states.async_set(RETURN, "28.0", TEMPERATURE)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 11)
    await tick(hass, freezer, 120)
    assert issue(hass, entry, "flow_return_swapped") is None  # judged at midnight
    # 09:11 to just after midnight.
    await tick(hass, freezer, 14 * 60 + 50)
    await tick(hass, freezer, 1)
    found = issue(hass, entry, "flow_return_swapped")
    assert found is not None
    assert found.translation_placeholders["spread"] == "4.0"
    assert found.translation_placeholders["entities"] == f"{FLOW}, {RETURN}"

    # A day with a normal spread clears it.
    hass.states.async_set(FLOW, "30.0", TEMPERATURE)
    await tick(hass, freezer, 24 * 60)
    await tick(hass, freezer, 1)
    assert issue(hass, entry, "flow_return_swapped") is None


@pytest.mark.freeze_time(START)
async def test_flow_rate_zero_while_heating(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    flow_rate = "sensor.boiler_pc0flow"
    hass.states.async_set(flow_rate, "0", {"unit_of_measurement": "L/min"})
    entry = await setup(hass, flow_rate=flow_rate)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    # Heating with a flow of 0 since the setup: 15 minutes are needed.
    await tick(hass, freezer, 11)
    await tick(hass, freezer, 3)
    assert issue(hass, entry, "flow_zero") is None
    await tick(hass, freezer, 2)
    found = issue(hass, entry, "flow_zero")
    assert found is not None
    assert found.translation_placeholders["entities"] == flow_rate
    hass.states.async_set(flow_rate, "14.5", {"unit_of_measurement": "L/min"})
    await tick(hass, freezer, 1)
    await tick(hass, freezer, 1)
    assert issue(hass, entry, "flow_zero") is None


@pytest.mark.freeze_time(START)
async def test_old_counter_at_the_start_adds_no_heating_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """At the start a counter comes with the time of its last change. Sorted
    by entity id, the old electricity counter (meterheat) comes after the
    temperatures and before the fresh heat counter (nrgheat): the sample clock
    must not go back to it, or the five hours since then count as heating
    (simon42 95035 #393: 188 heating hours on one day)."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    set_counters(hass, 1000.5, 300.5)
    hass.states.async_set(HEAT_DHW, "500.5", ENERGY)
    hass.states.async_set(ELEC_DHW, "200.5", ENERGY)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    hass.states.async_set(FLOW, "30.0", TEMPERATURE)
    hass.states.async_set(RETURN, "25.0", TEMPERATURE)
    freezer.tick(timedelta(hours=5))
    hass.states.async_set(HEAT_HEATING, "1012.5", ENERGY)
    hass.states.async_set(FLOW, "31.0", TEMPERATURE)
    hass.states.async_set(RETURN, "26.0", TEMPERATURE)
    entry = MockConfigEntry(domain=DOMAIN, title="WP", data=entry_data())
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    runtime = entry.runtime_data
    assert runtime.spread.seconds == 0
    assert runtime.flow.seconds == 0
    await tick(hass, freezer, 10)
    assert runtime.spread.seconds == pytest.approx(600, abs=1)
    assert runtime.spread.value == pytest.approx(5.0)


@pytest.mark.freeze_time(START)
async def test_key_figures_as_own_sensors(hass: HomeAssistant) -> None:
    """Heater share per mode and heating limit are sensors, not only attributes."""
    plain = await setup(hass)
    assert entity_id(hass, plain, "sensor", "aux_share_heating_season") is None
    assert entity_id(hass, plain, "sensor", "heating_limit") is None

    entry = await setup(hass, outdoor_temp=OUTDOOR, aux_heating=AUX)
    for key in (
        "aux_share_heating_month",
        "aux_share_heating_season",
        "aux_share_dhw_month",
        "aux_share_dhw_season",
        "heating_limit",
    ):
        found = entity_id(hass, entry, "sensor", key)
        assert found, key
        assert hass.states.get(found) is not None, key


@pytest.mark.freeze_time(START)
async def test_status_messages_entered_again_and_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A protection text without a mode, entered three times: conspicuous.
    Its repetition after a reload is no entry, waits are no finding."""
    entry = await setup(hass)
    problem = entity_id(hass, entry, "binary_sensor", "status_messages")
    status = entity_id(hass, entry, "sensor", "status_messages_status")
    # Fewer than 7 days observed and nothing found: no verdict yet.
    assert hass.states.get(problem).attributes["reason"] == "too_few_days"
    assert hass.states.get(status).state == "too_few_days"
    for text in ("Schaltspielsperre", "Netzbelastung", "aus"):
        hass.states.async_set(ACTIVITY, text)
        await tick(hass, freezer, 1)
    for _ in range(2):
        hass.states.async_set(ACTIVITY, "Durchflussüberwachung")
        await tick(hass, freezer, 1)
        hass.states.async_set(ACTIVITY, "Heizen")
        await tick(hass, freezer, 1)
    hass.states.async_set(ACTIVITY, "Durchflussüberwachung")
    await tick(hass, freezer, 1)
    # The last one waits ten minutes for a defrost, then it counts.
    assert hass.states.get(problem).attributes["most_frequent_count"] == 2
    await tick(hass, freezer, 10)
    state = hass.states.get(problem)
    assert state.state == "on"
    assert state.attributes["most_frequent"] == "Durchflussüberwachung"
    assert state.attributes["most_frequent_count"] == 3
    assert state.attributes["waiting"] == {"Netzbelastung": 1, "Schaltspielsperre": 1}
    assert hass.states.get(status).state == "problem"

    # A reload (restart): unavailable, then the same text again.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set(ACTIVITY, "unavailable")
    await tick(hass, freezer, 1)
    hass.states.async_set(ACTIVITY, "Durchflussüberwachung")
    await tick(hass, freezer, 1)
    assert hass.states.get(problem).attributes["most_frequent_count"] == 3
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["findings"]["status_messages"]["problem"] is True


@pytest.mark.freeze_time(START)
async def test_status_messages_before_a_defrost(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The flow monitor while the compressor runs through is normal (simon42
    95035 #362); with a stop, directly before a defrost it is part of the
    defrost; the same text amid a cycle without a defrost counts."""
    entry = await setup(hass)
    problem = entity_id(hass, entry, "binary_sensor", "status_messages")
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 20)
    # Running through: neither counted nor dropped before a defrost.
    hass.states.async_set(ACTIVITY, "Durchflussüberwachung")
    await tick(hass, freezer, 1)
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 15)
    assert hass.states.get(problem).attributes["entries_7d"] == 0

    # The compressor stops during the text, a defrost follows: part of it.
    for _ in range(4):
        hass.states.async_set(ACTIVITY, "Heizen")
        await tick(hass, freezer, 20)
        hass.states.async_set(ACTIVITY, "Durchflussüberwachung")
        hass.states.async_set(COMPRESSOR, "off")
        await tick(hass, freezer, 2)
        hass.states.async_set(COMPRESSOR, "on")
        hass.states.async_set(ACTIVITY, "Abtauen")
        await tick(hass, freezer, 4)
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 30)
    state = hass.states.get(problem)
    assert state.attributes["entries_7d"] == 0
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["events"]["status:before_defrost"] == 4

    # Amid the cycle with a stop, no defrost within ten minutes: counted.
    hass.states.async_set(ACTIVITY, "Durchflussüberwachung")
    hass.states.async_set(COMPRESSOR, "off")
    await tick(hass, freezer, 1)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 15)
    hass.states.async_set(ACTIVITY, "Abtauen")
    await tick(hass, freezer, 4)
    hass.states.async_set(ACTIVITY, "Heizen")
    await tick(hass, freezer, 1)
    assert hass.states.get(problem).attributes["entries_7d"] == 1
