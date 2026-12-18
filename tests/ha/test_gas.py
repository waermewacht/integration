"""Gas boiler entry: setup, analysis from recorded statistics, actions, options."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

import pytest
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.waermewacht.const import (
    CONF_CALORIFIC_VALUE,
    CONF_DESIGN_TEMP,
    CONF_ENTITIES,
    CONF_FLOW_IN_CIRCUIT,
    CONF_GAS_PRICE,
    CONF_KIND,
    CONF_NAME,
    CONF_Z_NUMBER,
    DOMAIN,
)

from .conftest import TEMPERATURE

GAS = "sensor.gas_meter"
OUTDOOR = "sensor.outdoor"
VOLUME = {
    "unit_of_measurement": "m³",
    "device_class": "gas",
    "state_class": "total_increasing",
}
ETA = 0.87
HS = 10.0  # kWh/m³, so 1 m³ = 10 kWh with Z = 1
DHW_PER_DAY = 6.0  # kWh gas
# 20 summer days at 20 °C, then 9 winter weeks from Monday 1.12.2025 at
# -6, -4, … 10 °C (a week each); now is 1.3.2026 (window 1.3.2025 - 28.2.2026).
SUMMER = [(date(2025, 7, 1) + timedelta(days=n), 20.0) for n in range(20)]
WINTER = [
    (date(2025, 12, 1) + timedelta(days=n), -6.0 + 2 * (n // 7)) for n in range(63)
]
# The same 9 weeks, only mild (2 … 10 °C): no frost, spread 8 K.
MILD_WINTER = [
    (date(2025, 12, 1) + timedelta(days=n), 2.0 + (n // 7)) for n in range(63)
]
NOW = datetime(2026, 3, 1, 11, tzinfo=UTC)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    recorder_mock: Recorder, enable_custom_integrations: None
) -> None:
    """The recorder must be set up before `hass` (listed first)."""


def gas_kwh(mean: float) -> float:
    """Gas per hour of a house with 100 W/K and a heating limit of 15 °C."""
    return max(0.0, 0.1 * (15.0 - mean)) / ETA + DHW_PER_DAY / 24


def import_statistics(
    hass: HomeAssistant,
    days: list[tuple[date, float]] | None = None,
    glitch: datetime | None = None,
) -> None:
    """Gas (m³) and outdoor statistics; at `glitch` the meter reports a
    reading 1000 times too high for one hour (Home Assistant books the fall
    back as a new cycle, adding the whole reading)."""
    tz = dt_util.get_default_time_zone()
    gas: list[StatisticData] = []
    outdoor: list[StatisticData] = []
    total = summed = previous = 0.0
    for day, mean in days if days is not None else [*SUMMER, *WINTER]:
        start = datetime.combine(day, datetime.min.time(), tzinfo=tz).astimezone(UTC)
        for hour in range(24):
            at = start + timedelta(hours=hour)
            total += gas_kwh(mean) / HS
            reading = total * 1000 if at == glitch else total
            summed += reading if reading < previous * 0.9 else reading - previous
            previous = reading
            gas.append(StatisticData(start=at, state=reading, sum=summed))
            outdoor.append(StatisticData(start=at, mean=mean, min=mean, max=mean))
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=None,
            source="recorder",
            statistic_id=GAS,
            unit_class="volume",
            unit_of_measurement="m³",
        ),
        gas,
    )
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC,
            has_sum=False,
            name=None,
            source="recorder",
            statistic_id=OUTDOOR,
            unit_class="temperature",
            unit_of_measurement="°C",
        ),
        outdoor,
    )


async def setup_gas(hass: HomeAssistant) -> MockConfigEntry:
    hass.states.async_set(GAS, "1234.5", VOLUME)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Gas",
        data={
            CONF_NAME: "Gas",
            CONF_KIND: "gas",
            CONF_ENTITIES: {"gas_total": GAS, "outdoor_temp": OUTDOOR},
        },
        options={
            CONF_CALORIFIC_VALUE: HS,
            CONF_Z_NUMBER: 1.0,
            CONF_DESIGN_TEMP: -12.0,
            CONF_GAS_PRICE: 12.0,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def state(hass: HomeAssistant, entry: MockConfigEntry, key: str):
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert entity_id, key
    return hass.states.get(entity_id)


@pytest.mark.freeze_time(NOW)
async def test_gas_boiler_from_statistics(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    import_statistics(hass)
    await async_wait_recording_done(hass)
    entry = await setup_gas(hass)
    # Before the first analysis (2 minutes after the start): unknown.
    first = state(hass, entry, "gas_heat_load_per_kelvin")
    assert first.state == "unknown"
    assert first.attributes["reason"] == "not_analysed_yet"

    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    per_kelvin = state(hass, entry, "gas_heat_load_per_kelvin")
    assert float(per_kelvin.state) == pytest.approx(100, abs=1)
    assert per_kelvin.attributes["dhw_method"] == "summer_base"
    assert per_kelvin.attributes["reason"] is None
    assert float(state(hass, entry, "gas_heat_load_design").state) == pytest.approx(
        3.2, abs=0.05
    )
    assert float(state(hass, entry, "gas_heating_limit").state) == pytest.approx(
        15.0, abs=0.1
    )
    dhw = state(hass, entry, "gas_dhw_share")
    assert dhw.attributes["summer_days"] == 20
    assert dhw.attributes["summer_base_kwh_per_day"] == pytest.approx(DHW_PER_DAY)
    gas = sum(gas_kwh(mean) * 24 for _, mean in [*SUMMER, *WINTER])
    assert float(dhw.state) == pytest.approx(100 * DHW_PER_DAY * 83 / gas, abs=0.1)
    year = state(hass, entry, "gas_consumption_year")
    assert float(year.state) == pytest.approx(gas, rel=1e-3)
    assert year.attributes["days"] == 83
    assert year.attributes["complete"] is False
    cost = state(hass, entry, "gas_cost_year")
    assert float(cost.state) == pytest.approx(gas * 0.12, rel=1e-3)
    # A gas boiler has no heat pump entities, only the report button.
    assert state(hass, entry, "gas_heat_per_degree_day") is not None
    assert [
        e.unique_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.domain in ("binary_sensor", "button")
    ] == [f"{entry.entry_id}_issue_report"]

    # The report for a bug report: roles and properties, no entity ids.
    button = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{entry.entry_id}_issue_report"
    )
    with patch(
        "custom_components.waermewacht.issue_report.persistent_notification.async_create"
    ) as create:
        await hass.services.async_call(
            "button", "press", {"entity_id": button}, blocking=True
        )
    message = create.call_args.args[1]
    assert create.call_args.kwargs["notification_id"] == (
        f"waermewacht_issue_report_{entry.entry_id}"
    )
    assert "kind: gas boiler" in message
    assert (
        "gas_total: no registry entry, m³, gas, total_increasing, state 1234.5"
        in message
    )
    assert "hot water: summer_base, 20 summer days" in message
    assert "gas_price: 12.0" in message
    assert "open: none" in message
    assert GAS not in message and OUTDOOR not in message

    # The action heat_load: by default the last 365 days.
    load = await hass.services.async_call(
        DOMAIN,
        "heat_load",
        {"config_entry": entry.entry_id, "design_outdoor_temp": -10.0},
        blocking=True,
        return_response=True,
    )
    assert load["sufficient"] is True
    assert load["standard_kw"] == pytest.approx(3.0, abs=0.05)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "report",
            {"config_entry": entry.entry_id},
            blocking=True,
            return_response=True,
        )

    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.freeze_time(NOW)
async def test_gas_boiler_mild_weeks_preliminary(hass: HomeAssistant) -> None:
    """Only mild weeks: the line as preliminary attributes, states unknown."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    import_statistics(hass, [*SUMMER, *MILD_WINTER])
    await async_wait_recording_done(hass)
    entry = await setup_gas(hass)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    per_kelvin = state(hass, entry, "gas_heat_load_per_kelvin")
    assert per_kelvin.state == "unknown"
    assert per_kelvin.attributes["reason"] == "spread_too_small"
    assert per_kelvin.attributes["preliminary"] is True
    assert per_kelvin.attributes["slope_kw_per_k"] == pytest.approx(-0.1, abs=0.002)
    assert per_kelvin.attributes["heating_limit"] == pytest.approx(15.0, abs=0.1)
    assert per_kelvin.attributes["standard_kw"] is None
    assert state(hass, entry, "gas_heat_load_design").state == "unknown"
    assert state(hass, entry, "gas_heating_limit").state == "unknown"

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_gas_setup_flow(hass: HomeAssistant) -> None:
    hass.states.async_set(GAS, "1234.5", VOLUME)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Wärmepumpe", "source": "gas"}
    )
    assert result["step_id"] == "gas"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"outdoor_temp": OUTDOOR}
    )
    assert result["errors"] == {"base": "gas_none"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"gas_total": GAS, "outdoor_temp": OUTDOOR}
    )
    assert result["errors"] == {"base": "gas_calorific_value"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "gas_total": GAS,
            "outdoor_temp": OUTDOOR,
            "calorific_value": 11.2,
            "z_number": 0.95,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Gasheizung"
    assert result["data"] == {
        CONF_NAME: "Gasheizung",
        CONF_KIND: "gas",
        CONF_ENTITIES: {"gas_total": GAS, "outdoor_temp": OUTDOOR},
    }
    assert result["options"] == {CONF_CALORIFIC_VALUE: 11.2, CONF_Z_NUMBER: 0.95}
    assert result["result"].unique_id == f"gas:{GAS}"
    await hass.async_block_till_done()

    # Options: efficiency and prices, the conversion stays editable.
    entry = result["result"]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "gas"
    # The summary on top (Home Assistant in English in the tests).
    summary = result["description_placeholders"]["summary"]
    assert summary.startswith("**Set up**\n- **Kind:** Gas boiler\n")
    assert "- No gas price: no costs." in summary
    # Euros in the cent field (issue #24): asked back, the summary stays.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"boiler_efficiency": 0.8, "gas_price": 0.115, "calorific_value": 11.0},
    )
    assert result["errors"] == {"base": "gas_price_unit"}
    assert result["description_placeholders"]["value"] == "0.115"
    assert "summary" in result["description_placeholders"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"boiler_efficiency": 0.8, "gas_price": 11.5, "calorific_value": 11.0},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        "boiler_efficiency": 0.8,
        "gas_price": 11.5,
        "calorific_value": 11.0,
    }
    await hass.async_block_till_done()
    assert entry.runtime_data.efficiency == 0.8

    # The same meter again: an own text that points to the existing entry.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Gas 2", "source": "gas"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "gas_total": GAS,
            "outdoor_temp": OUTDOOR,
            "calorific_value": 11.2,
            "z_number": 0.95,
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "gas_already_configured"
    assert result["description_placeholders"] == {"title": "Gasheizung"}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_gas_counter_without_statistics_is_refused(hass: HomeAssistant) -> None:
    hass.states.async_set(GAS, "12.0", {**VOLUME, "state_class": "measurement"})
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Gas", "source": "gas"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"gas_heating": GAS, "outdoor_temp": OUTDOOR, "gas_total": GAS},
    )
    assert result["errors"] == {"base": "gas_twice"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"gas_heating": GAS, "outdoor_temp": OUTDOOR}
    )
    assert result["errors"] == {"base": "gas_no_statistics"}


async def test_gas_own_sensor_as_source_is_refused(hass: HomeAssistant) -> None:
    hass.states.async_set(GAS, "12.0", VOLUME)
    own = er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, "01JZ_outdoor", suggested_object_id="gas_outdoor"
    )
    hass.states.async_set(own.entity_id, "3.0", TEMPERATURE)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Gas", "source": "gas"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"gas_heating": GAS, "outdoor_temp": own.entity_id}
    )
    assert result["errors"] == {"base": "own_entity"}


async def test_gas_reconfigure_keeps_prices(hass: HomeAssistant) -> None:
    kwh = {**VOLUME, "unit_of_measurement": "kWh", "device_class": "energy"}
    hass.states.async_set(GAS, "1234.5", kwh)
    hass.states.async_set("sensor.gas_dhw", "321.0", kwh)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Gas",
        data={
            CONF_NAME: "Gas",
            CONF_KIND: "gas",
            CONF_ENTITIES: {"gas_total": GAS, "outdoor_temp": OUTDOOR},
        },
        # The efficiency is set under the cog, not in the form: it stays.
        options={CONF_GAS_PRICE: 12.0, "boiler_efficiency": 0.8},
        unique_id=f"gas:{GAS}",
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "gas"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"gas_heating": GAS, "gas_dhw": "sensor.gas_dhw", "outdoor_temp": OUTDOOR},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_ENTITIES] == {
        "gas_heating": GAS,
        "gas_dhw": "sensor.gas_dhw",
        "outdoor_temp": OUTDOOR,
    }
    assert entry.options == {CONF_GAS_PRICE: 12.0, "boiler_efficiency": 0.8}
    # The heating counter is the main counter now (same entity here).
    assert entry.unique_id == f"gas:{GAS}"

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"gas_heating": "sensor.gas_dhw", "outdoor_temp": OUTDOOR}
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == "gas:sensor.gas_dhw"


FLOW = "sensor.boiler_flow"


def import_flow_statistics(hass: HomeAssistant) -> None:
    """The winter weeks on the heating curve 35 °C - 0.8 K per K."""
    tz = dt_util.get_default_time_zone()
    rows = []
    for day, mean in WINTER:
        start = datetime.combine(day, datetime.min.time(), tzinfo=tz).astimezone(UTC)
        flow = 35.0 - 0.8 * mean
        rows.extend(
            StatisticData(
                start=start + timedelta(hours=h), mean=flow, min=flow, max=flow
            )
            for h in range(24)
        )
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC,
            has_sum=False,
            name=None,
            source="recorder",
            statistic_id=FLOW,
            unit_class="temperature",
            unit_of_measurement="°C",
        ),
        rows,
    )


@pytest.mark.freeze_time(NOW)
async def test_gas_boiler_flow_temperature(hass: HomeAssistant) -> None:
    """A heating counter and the boiler's flow: the flow at 0 °C and at the
    design temperature from the heating curve (35 °C - 0.8 K per K)."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    import_statistics(hass)
    import_flow_statistics(hass)
    await async_wait_recording_done(hass)
    hass.states.async_set(GAS, "1234.5", VOLUME)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    hass.states.async_set(FLOW, "38.0", {**TEMPERATURE, "state_class": "measurement"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Gas",
        data={
            CONF_NAME: "Gas",
            CONF_KIND: "gas",
            CONF_ENTITIES: {
                "gas_heating": GAS,
                "outdoor_temp": OUTDOOR,
                "flow_temp": FLOW,
            },
        },
        options={CONF_CALORIFIC_VALUE: HS, CONF_Z_NUMBER: 1.0, CONF_DESIGN_TEMP: -12.0},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    at_zero = state(hass, entry, "gas_flow_at_zero")
    assert float(at_zero.state) == pytest.approx(35.0, abs=0.1)
    assert at_zero.attributes["reason"] is None
    assert at_zero.attributes["slope"] == pytest.approx(-0.8, abs=0.01)
    assert at_zero.attributes["days"] == 63
    assert at_zero.attributes["coldest_day"] == pytest.approx(-6.0)
    assert at_zero.attributes["dhw_method"] == "heating_only"
    assert at_zero.attributes["flow_selection"] == "heating_heat"
    design = state(hass, entry, "gas_flow_at_design")
    assert float(design.state) == pytest.approx(44.6, abs=0.1)
    assert design.attributes["design_temp"] == -12.0
    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.freeze_time(NOW)
async def test_gas_flow_sensor_in_the_heating_circuit(hass: HomeAssistant) -> None:
    """The box in the form: a total counter without a hot water counter
    still gives the flow, from the hours the circuit ran; unticked again
    under Reconfigure, the flow needs the hot water counter."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    import_statistics(hass)
    import_flow_statistics(hass)
    await async_wait_recording_done(hass)
    hass.states.async_set(GAS, "1234.5", VOLUME)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    hass.states.async_set(FLOW, "38.0", {**TEMPERATURE, "state_class": "measurement"})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Gas", "source": "gas"}
    )
    assert result["step_id"] == "gas"
    assert CONF_FLOW_IN_CIRCUIT in result["data_schema"].schema
    form = {
        "gas_total": GAS,
        "outdoor_temp": OUTDOOR,
        "flow_temp": FLOW,
        CONF_CALORIFIC_VALUE: HS,
        CONF_Z_NUMBER: 1.0,
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**form, CONF_FLOW_IN_CIRCUIT: True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_FLOW_IN_CIRCUIT] is True
    entry = result["result"]
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    at_zero = state(hass, entry, "gas_flow_at_zero")
    assert float(at_zero.state) == pytest.approx(35.0, abs=0.1)
    assert at_zero.attributes["reason"] is None
    assert at_zero.attributes["flow_selection"] == "heating_circuit"
    assert at_zero.attributes["dhw_method"] == "summer_base"
    assert at_zero.attributes["days"] == 63

    # Reconfigure shows the box ticked; unticked, the old rule applies.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id}
    )
    assert result["step_id"] == "gas"
    schema = result["data_schema"].schema
    (key,) = (k for k in schema if k == CONF_FLOW_IN_CIRCUIT)
    assert key.default() is True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**form, CONF_FLOW_IN_CIRCUIT: False}
    )
    assert result["reason"] == "reconfigure_successful"
    assert CONF_FLOW_IN_CIRCUIT not in entry.data
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    at_zero = state(hass, entry, "gas_flow_at_zero")
    assert at_zero.state == "unknown"
    assert at_zero.attributes["reason"] == "flow_needs_dhw_counter"
    assert at_zero.attributes["flow_selection"] == "heating_heat"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_gas_flow_without_statistics_is_refused(hass: HomeAssistant) -> None:
    hass.states.async_set(GAS, "1234.5", VOLUME)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    hass.states.async_set(FLOW, "38.0", TEMPERATURE)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Gas", "source": "gas"}
    )
    assert result["step_id"] == "gas"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "gas_total": GAS,
            "outdoor_temp": OUTDOOR,
            "flow_temp": FLOW,
            CONF_CALORIFIC_VALUE: HS,
            CONF_Z_NUMBER: 1.0,
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "gas_flow_no_statistics"}


def winter_and_summer_readings() -> list[tuple[datetime, float]]:
    """Gas meter (kWh) of the test house: summer from 1.7. to 21.7.2025, then
    weekly through the nine winter weeks from Monday 1.12.2025."""
    tz = dt_util.get_default_time_zone()
    days = dict([*SUMMER, *WINTER])
    total = 1000.0
    readings = []
    day = date(2025, 7, 1)
    end = date(2026, 2, 2)
    while day <= end:
        at = datetime.combine(day, datetime.min.time(), tzinfo=tz)
        if day in (date(2025, 7, 1), date(2025, 7, 21)) or (
            day >= date(2025, 12, 1) and (day - date(2025, 12, 1)).days % 7 == 0
        ):
            readings.append((at, total))
        if day in days:
            total += gas_kwh(days[day]) * 24
        day += timedelta(days=1)
    return readings


@pytest.mark.freeze_time(NOW)
async def test_gas_boiler_with_readings_by_hand(hass: HomeAssistant) -> None:
    """No counter: readings by hand through the number entity and the action;
    each period between two readings is a point of the signature."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    import_statistics(hass)  # the outdoor temperature (and an unused meter)
    await async_wait_recording_done(hass)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Gas", "source": "gas"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"outdoor_temp": OUTDOOR, "manual_unit": "kwh", "gas_total": GAS},
    )
    assert result["errors"] == {"base": "gas_manual_and_counter"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"outdoor_temp": OUTDOOR, "manual_unit": "kwh"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["manual_unit"] == "kwh"
    assert result["data"][CONF_ENTITIES] == {"outdoor_temp": OUTDOOR}
    entry = result["result"]
    await hass.async_block_till_done()
    entry.runtime_data.design_temp = -12.0

    for at, value in winter_and_summer_readings():
        await hass.services.async_call(
            DOMAIN,
            "add_gas_reading",
            {"config_entry": entry.entry_id, "reading": value, "time": at.isoformat()},
            blocking=True,
        )
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    per_kelvin = state(hass, entry, "gas_heat_load_per_kelvin")
    assert per_kelvin.state != "unknown", per_kelvin.attributes
    assert float(per_kelvin.state) == pytest.approx(100, abs=2)
    assert per_kelvin.attributes["dhw_method"] == "summer_base"
    dhw = state(hass, entry, "gas_dhw_share")
    assert dhw.attributes["summer_base_kwh_per_day"] == pytest.approx(DHW_PER_DAY)

    # The number entity: the last reading; a lower one is refused.
    number = er.async_get(hass).async_get_entity_id(
        "number", DOMAIN, f"{entry.entry_id}_gas_reading"
    )
    assert number
    last = winter_and_summer_readings()[-1][1]
    assert float(hass.states.get(number).state) == pytest.approx(last)
    assert hass.states.get(number).attributes["readings"] == 12
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": number, "value": last - 1},
            blocking=True,
        )
    await hass.services.async_call(
        "number", "set_value", {"entity_id": number, "value": last + 5}, blocking=True
    )
    assert hass.states.get(number).attributes["readings"] == 13

    # The action heat_load works on the readings too.
    load = await hass.services.async_call(
        DOMAIN,
        "heat_load",
        {"config_entry": entry.entry_id, "design_outdoor_temp": -10.0},
        blocking=True,
        return_response=True,
    )
    assert load["sufficient"] is True
    assert load["standard_kw"] == pytest.approx(3.0, abs=0.1)

    # Removing a reading; one that does not exist is an error.
    first = winter_and_summer_readings()[0][0]
    await hass.services.async_call(
        DOMAIN,
        "remove_gas_reading",
        {"config_entry": entry.entry_id, "time": first.isoformat()},
        blocking=True,
    )
    assert hass.states.get(number).attributes["readings"] == 12
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "remove_gas_reading",
            {"config_entry": entry.entry_id, "time": first.isoformat()},
            blocking=True,
        )
    assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.freeze_time(NOW)
async def test_gas_counter_glitch_is_left_out(hass: HomeAssistant) -> None:
    """On the second summer day the meter shows 1000 times its reading for
    an hour: the jump and the fall back (only some 9 kWh, under the bound)
    are left out; the two hours' real gas is missing, nothing more."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    tz = dt_util.get_default_time_zone()
    day = datetime.combine(SUMMER[1][0], datetime.min.time(), tzinfo=tz)
    import_statistics(hass, glitch=(day + timedelta(hours=12)).astimezone(UTC))
    await async_wait_recording_done(hass)
    entry = await setup_gas(hass)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert entry.runtime_data.hours_implausible == 2
    gas = sum(gas_kwh(mean) * 24 for _, mean in [*SUMMER, *WINTER])
    year = state(hass, entry, "gas_consumption_year")
    assert float(year.state) == pytest.approx(gas - 2 * gas_kwh(20.0), abs=0.05)
    assert await hass.config_entries.async_unload(entry.entry_id)


STARTS = "sensor.boiler_burnstarts"
BURNER_MIN = "sensor.boiler_burnworkmin"
STARTS_ATTRS = {"state_class": "total_increasing"}
MINUTES_ATTRS = {
    "unit_of_measurement": "min",
    "device_class": "duration",
    "state_class": "total_increasing",
}
# Two weeks before NOW: a cold one (-2 °C, 12 starts and 12 h a day: an
# hour per start), then a mild one (12 °C, 72 starts and 6 h: 5 minutes).
BURNER_DAYS = [
    (date(2026, 2, 15) + timedelta(days=n), -2.0 if n < 7 else 12.0) for n in range(14)
]


def import_burner_statistics(hass: HomeAssistant) -> None:
    tz = dt_util.get_default_time_zone()
    starts: list[StatisticData] = []
    minutes: list[StatisticData] = []
    total_starts = total_minutes = 0.0
    for day, mean in BURNER_DAYS:
        start = datetime.combine(day, datetime.min.time(), tzinfo=tz).astimezone(UTC)
        for hour in range(24):
            at = start + timedelta(hours=hour)
            total_starts += 0.5 if mean < 0 else 3.0
            total_minutes += 30.0 if mean < 0 else 15.0
            starts.append(StatisticData(start=at, state=total_starts, sum=total_starts))
            minutes.append(
                StatisticData(start=at, state=total_minutes, sum=total_minutes)
            )
    for statistic_id, unit_class, unit, rows in (
        (STARTS, None, None, starts),
        (BURNER_MIN, "duration", "min", minutes),
    ):
        async_import_statistics(
            hass,
            StatisticMetaData(
                mean_type=StatisticMeanType.NONE,
                has_sum=True,
                name=None,
                source="recorder",
                statistic_id=statistic_id,
                unit_class=unit_class,
                unit_of_measurement=unit,
            ),
            rows,
        )


def boiler_device(hass: HomeAssistant) -> None:
    """The gas counter and the burner counters on one device (EMS-ESP)."""
    source = MockConfigEntry(domain="mqtt")
    source.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("mqtt", "ems-esp-boiler")}
    )
    registry = er.async_get(hass)
    for unique_id, object_id in (
        ("boiler_gasmeter", "gas_meter"),
        ("boiler_burnstarts", "boiler_burnstarts"),
        ("boiler_burnworkmin", "boiler_burnworkmin"),
    ):
        registry.async_get_or_create(
            "sensor",
            "mqtt",
            unique_id,
            suggested_object_id=object_id,
            device_id=device.id,
            config_entry=source,
        )


@pytest.mark.freeze_time(NOW)
async def test_gas_burner_starts_and_run_time(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    import_statistics(hass, [*SUMMER, *WINTER, *BURNER_DAYS])
    import_burner_statistics(hass)
    await async_wait_recording_done(hass)
    boiler_device(hass)
    hass.states.async_set(GAS, "1234.5", VOLUME)
    hass.states.async_set(OUTDOOR, "3.0", TEMPERATURE)
    hass.states.async_set(STARTS, "5000", STARTS_ATTRS)
    hass.states.async_set(BURNER_MIN, "90000", MINUTES_ATTRS)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Wärmepumpe", "source": "gas"}
    )
    gas_form = {
        "gas_total": GAS,
        "outdoor_temp": OUTDOOR,
        "calorific_value": HS,
        "z_number": 1.0,
    }
    # A counter without statistics or a run time without a unit of time.
    hass.states.async_set("sensor.starts_now", "12", {})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**gas_form, "burner": {"burner_starts": "sensor.starts_now"}},
    )
    assert result["errors"] == {"base": "burner_no_statistics"}
    hass.states.async_set(
        "sensor.burner_percent",
        "40",
        {"state_class": "total", "unit_of_measurement": "%"},
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**gas_form, "burner": {"burner_hours": "sensor.burner_percent"}},
    )
    assert result["errors"] == {"base": "burner_hours_unit"}
    # A temperature as starts: named as such, not as missing statistics.
    hass.states.async_set(
        "sensor.flue_temp",
        "60",
        {
            "state_class": "measurement",
            "unit_of_measurement": "°C",
            "device_class": "temperature",
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**gas_form, "burner": {"burner_starts": "sensor.flue_temp"}},
    )
    assert result["errors"] == {"base": "burner_starts_unit"}
    # Left empty: found on the device of the gas counter.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**gas_form, "burner": {}}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ENTITIES] == {
        "gas_total": GAS,
        "outdoor_temp": OUTDOOR,
        "burner_starts": STARTS,
        "burner_hours": BURNER_MIN,
    }
    entry = result["result"]
    await hass.async_block_till_done()
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()

    # The last 7 days are the mild week: 72 starts a day, 6 h, 5 minutes.
    per_day = state(hass, entry, "gas_burner_starts_per_day")
    assert float(per_day.state) == pytest.approx(72)
    assert per_day.attributes["reason"] is None
    assert per_day.attributes["days"] == 7
    assert float(state(hass, entry, "gas_burner_hours_per_day").state) == pytest.approx(
        6
    )
    assert float(
        state(hass, entry, "gas_burner_minutes_per_start").state
    ) == pytest.approx(5)
    assert float(
        state(hass, entry, "gas_burner_starts_per_hour").state
    ) == pytest.approx(12)
    bands = per_day.attributes["by_outdoor"]
    assert [(b["from"], b["to"], b["days"]) for b in bands] == [
        (-5, 0, 7),
        (10, 15, 7),
    ]
    assert bands[0]["minutes_per_start"] == pytest.approx(60)

    # Reconfigure shows them and can take them out.
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id}
    )
    assert result["step_id"] == "gas"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**gas_form, "burner": {"burner_starts": STARTS}}
    )
    assert result["type"] is FlowResultType.ABORT
    assert entry.data[CONF_ENTITIES] == {
        "gas_total": GAS,
        "outdoor_temp": OUTDOOR,
        "burner_starts": STARTS,
    }
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)
