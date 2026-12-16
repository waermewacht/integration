"""Actions performance_curve and heat_load on recorded statistics."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.waermewacht.const import DOMAIN
from custom_components.waermewacht.energy import Totals
from custom_components.waermewacht.periods import Period

from .conftest import ELEC_HEATING, ENERGY, FLOW, HEAT_HEATING, TEMPERATURE, entry_data

OUTDOOR = "sensor.boiler_outdoortemp"
# Three full local days (Berlin, winter time) ending yesterday.
FIRST_HOUR = datetime(2026, 1, 11, 23, tzinfo=UTC)
HOURS = 72
NOW = FIRST_HOUR + timedelta(hours=HOURS + 10)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    recorder_mock: Recorder, enable_custom_integrations: None
) -> None:
    """The recorder must be set up before `hass` (listed first)."""


def import_series(
    hass: HomeAssistant, statistic_id: str, *, mean: bool, hours: int = HOURS
) -> None:
    rows: list[StatisticData] = []
    for i in range(hours):
        start = FIRST_HOUR + timedelta(hours=i)
        if mean:
            rows.append(StatisticData(start=start, mean=1.0, min=0.5, max=1.5))
        elif statistic_id == HEAT_HEATING:
            rows.append(StatisticData(start=start, sum=1.0 * (i + 1)))
        else:
            rows.append(StatisticData(start=start, sum=0.25 * (i + 1)))
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC if mean else StatisticMeanType.NONE,
            has_sum=not mean,
            name=None,
            source="recorder",
            statistic_id=statistic_id,
            unit_class="temperature" if mean else "energy",
            unit_of_measurement="°C" if mean else "kWh",
        ),
        rows,
    )


async def setup(hass: HomeAssistant, with_outdoor: bool) -> MockConfigEntry:
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set(HEAT_HEATING, "72.0", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    entities = {"heat_heating": HEAT_HEATING, "elec_heating": ELEC_HEATING}
    if with_outdoor:
        entities["outdoor_temp"] = OUTDOOR
    entry = MockConfigEntry(
        domain=DOMAIN, title="WP", data=entry_data(entities=entities)
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.freeze_time(NOW)
async def test_curve_and_heat_load(hass: HomeAssistant) -> None:
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    import_series(hass, OUTDOOR, mean=True)
    await async_wait_recording_done(hass)
    entry = await setup(hass, with_outdoor=True)
    window = {
        "config_entry": entry.entry_id,
        "start": FIRST_HOUR.isoformat(),
        "end": (FIRST_HOUR + timedelta(hours=HOURS)).isoformat(),
    }

    curve = await hass.services.async_call(
        DOMAIN, "performance_curve", window, blocking=True, return_response=True
    )
    # Three days at 1 °C: one class, too few days for a ratio (7 needed).
    assert sum(row["days"] for row in curve["classes"]) == 3
    assert all(row["ratio"] is None for row in curve["classes"])

    load = await hass.services.async_call(
        DOMAIN, "heat_load", window, blocking=True, return_response=True
    )
    assert load["sufficient"] is False
    assert "too_few_weeks" in load["reasons"]

    # Three days at 1 °C: 19 K·d each (G20/15), 24 kWh of heating heat each.
    report = await hass.services.async_call(
        DOMAIN, "report", window, blocking=True, return_response=True
    )
    assert report["degree_days"]["degree_days"] == pytest.approx(57.0)
    assert report["degree_days"]["kwh_per_degree_day"] == pytest.approx(1.26)
    assert [m["degree_days"]["days_counted"] for m in report["months"]] == [3]


WEEK_HOURS = 7 * 24  # FIRST_HOUR is Monday 12 January, 00:00 local


@pytest.mark.freeze_time(FIRST_HOUR + timedelta(hours=WEEK_HOURS + 10))
async def test_heat_load_from_the_current_season(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Statistics only in this season (a new user): the heat load sensors
    show the current season so far instead of an empty previous one, and the
    action heat_load follows them by default."""
    for statistic_id, mean in (
        (HEAT_HEATING, False),
        (ELEC_HEATING, False),
        (OUTDOOR, True),
    ):
        import_series(hass, statistic_id, mean=mean, hours=WEEK_HOURS)
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    # The counters stand where their statistics end.
    hass.states.async_set(HEAT_HEATING, f"{WEEK_HOURS:.1f}", ENERGY)
    hass.states.async_set(ELEC_HEATING, f"{WEEK_HOURS / 4:.1f}", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
            }
        ),
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    state = hass.states.get(
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_heat_load_per_kelvin"
        )
    )
    assert state.state == "unknown"  # one week, eight needed
    assert state.attributes["season"] == "current"
    assert state.attributes["start"] == "2025-07-01T00:00:00+02:00"
    assert state.attributes["week_count"] == 1
    assert "too_few_weeks" in state.attributes["reasons"]

    load = await hass.services.async_call(
        DOMAIN,
        "heat_load",
        {"config_entry": entry.entry_id},
        blocking=True,
        return_response=True,
    )
    assert load["start"] == "2025-07-01T00:00:00+02:00"
    assert load["week_count"] == 1


@pytest.mark.freeze_time(NOW)
async def test_rebuild_history_button(hass: HomeAssistant) -> None:
    """ "Recalculate look-back" brings back the energy before the setup from
    the statistics (here after the marks were lost)."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    await async_wait_recording_done(hass)
    entry = await setup(hass, with_outdoor=False)
    marks = entry.runtime_data.marks
    before = {p: marks.marks[p].as_dict() for p in (Period.SEASON, Period.TOTAL)}
    assert before[Period.TOTAL]["heat_heating"] < 0  # energy before the setup

    for period in before:
        marks.marks[period] = Totals()
    button = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{entry.entry_id}_rebuild_history"
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": button}, blocking=True
    )
    await hass.async_block_till_done()
    assert {p: marks.marks[p].as_dict() for p in before} == before


@pytest.mark.freeze_time(NOW)
async def test_needs_an_outdoor_temperature(hass: HomeAssistant) -> None:
    entry = await setup(hass, with_outdoor=False)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "performance_curve",
            {"config_entry": entry.entry_id},
            blocking=True,
            return_response=True,
        )


STARTS = "sensor.boiler_totalcompstarts"


@pytest.mark.freeze_time(NOW)
async def test_starts_season_from_the_statistics(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The counter's statistics reach back to 12 January only: the season
    count starts there and says so."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    import_series(hass, OUTDOOR, mean=True)
    import_series(hass, FLOW, mean=True)
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=None,
            source="recorder",
            statistic_id=STARTS,
            unit_class=None,
            unit_of_measurement=None,
        ),
        [
            StatisticData(
                start=FIRST_HOUR + timedelta(hours=i), state=2000 + i, sum=float(i)
            )
            for i in range(HOURS)
        ],
    )
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set(HEAT_HEATING, "72.0", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    hass.states.async_set(STARTS, "2090", {"state_class": "total_increasing"})
    hass.states.async_set(FLOW, "30.0", TEMPERATURE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
                "starts_total": STARTS,
                "flow_temp": FLOW,
            }
        ),
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    await hass.async_block_till_done()

    found = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_starts_season"
    )
    state = hass.states.get(found)
    assert state.state == "90"
    assert state.attributes["since"] == FIRST_HOUR.isoformat()

    # Three days are too few for the heating curve: unknown, with reasons.
    flow = hass.states.get(
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_flow_at_zero"
        )
    )
    assert flow.state == "unknown"
    assert "too_few_days" in flow.attributes["reasons"]


@pytest.mark.freeze_time(NOW)
async def test_starts_season_without_statistics(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A start counter without state class (P1P2MQTT) has no statistics: the
    season count starts at the first value seen and survives a reload."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    import_series(hass, OUTDOOR, mean=True)
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set(HEAT_HEATING, "72.0", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    hass.states.async_set(STARTS, "1806", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
                "starts_total": STARTS,
            }
        ),
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    found = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_starts_season"
    )
    state = hass.states.get(found)
    assert state.state == "0"
    since = state.attributes["since"]

    hass.states.async_set(STARTS, "1810", {})
    await hass.async_block_till_done()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    state = hass.states.get(found)
    assert state.state == "4"
    assert state.attributes["since"] == since


@pytest.mark.freeze_time(NOW)
async def test_spread_standby_and_oversize_from_the_diary(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The daily analysis turns the diary into the health figures."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    import_series(hass, OUTDOOR, mean=True)
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set(HEAT_HEATING, "72.0", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    hass.states.async_set(FLOW, "30.0", TEMPERATURE)
    hass.states.async_set("sensor.boiler_hptc0", "25.0", TEMPERATURE)
    hass.states.async_set("sensor.boiler_hpactivity", "aus")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
                "flow_temp": FLOW,
                "return_temp": "sensor.boiler_hptc0",
                "activity": "sensor.boiler_hpactivity",
            }
        ),
        options={"rated_power_kw": 8.0},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # 37 days of diary: 25 W standby, the last 7 days 45 W; the last 7 days
    # cold with 12 h of heating at a spread of 5 K.
    today = NOW.astimezone(dt_util.get_default_time_zone()).date()
    diary = []
    for n in range(37, 0, -1):
        recent = n <= 7
        watts = 45 if recent else 25
        diary.append(
            {
                "day": (today - timedelta(days=n)).isoformat(),
                "outdoor": 1.0 if recent else 8.0,
                "run_seconds": 12 * 3600,
                "spread": {"weighted": 5.0 * 12 * 3600, "seconds": 12 * 3600}
                if recent
                else {"weighted": 0.0, "seconds": 0.0},
                "energy": {"standby_heating": watts * 12 / 1000}
                | ({"heat_heating": 40.0, "elec_heating": 10.0} if recent else {}),
                # Carnot efficiency factor: flow 35 °C, spread 5 K, 0 °C
                # outside while heating (sink 32.5 °C, Carnot COP 9.405).
                "flow": {"weighted": 35.0 * 12 * 3600, "seconds": 12 * 3600}
                if recent
                else {"weighted": 0.0, "seconds": 0.0},
                "outdoor_heating": {"weighted": 0.0, "seconds": 12 * 3600}
                if recent
                else {"weighted": 0.0, "seconds": 0.0},
            }
        )
    entry.runtime_data.diary = diary
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    await hass.async_block_till_done()

    def state(key: str):
        found = er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_{key}"
        )
        assert found, key
        return hass.states.get(found)

    assert float(state("spread_7d").state) == pytest.approx(5.0)
    oversize = state("oversize_factor")
    assert oversize.state == "unknown"  # three days give no heat load
    assert oversize.attributes["reason"] == "heat_load_insufficient"
    assert oversize.attributes["rated_kw"] == 8.0
    # Seven heating days (all in January): the month has a factor, COP 4
    # against a Carnot COP of 9.405; the season needs 14 days.
    factor = state("efficiency_factor")
    assert factor.state == "unknown"
    assert factor.attributes["reason"] == "too_few_days"
    assert factor.attributes["days"] == 7
    assert factor.attributes["month"]["value"] == pytest.approx(0.43)
    assert factor.attributes["sink"] == "mean_flow_return"
    assert factor.attributes["field_reference"]["mean"] == 0.39
    # Winter since 1 November: the same seven days, too few.
    assert factor.attributes["winter"]["days"] == 7
    assert factor.attributes["winter"]["reason"] == "too_few_days"
    # Standby rose from 25 W to 45 W: more than +50 % and +10 W.
    standby = state("standby")
    assert standby.attributes["rising"] is True


@pytest.mark.freeze_time(NOW)
async def test_efficiency_factor_with_the_brine(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A brine/water heat pump (source temperature mapped): the Carnot
    source is the brine while heating from the diary, not the outdoor
    temperature, and the air/water field values are left out."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    import_series(hass, OUTDOOR, mean=True)
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    brine = "sensor.vitocal_primary_supply_temperature"
    hass.states.async_set(HEAT_HEATING, "72.0", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    hass.states.async_set(brine, "8.0", TEMPERATURE)
    hass.states.async_set(FLOW, "30.0", TEMPERATURE)
    hass.states.async_set("sensor.boiler_hptc0", "25.0", TEMPERATURE)
    hass.states.async_set("sensor.boiler_hpactivity", "aus")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
                "flow_temp": FLOW,
                "return_temp": "sensor.boiler_hptc0",
                "activity": "sensor.boiler_hpactivity",
                "source_temp": brine,
            }
        ),
    )
    entry.add_to_hass(hass)
    # Left from before the source temperature was entered.
    er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_defrosts_today", config_entry=entry
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    # A brine heat pump never defrosts: no sensor, the old one is removed.
    assert (
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_defrosts_today"
        )
        is None
    )

    # 7 heating days: flow 35 °C, spread 5 K (sink 32.5 °C), 0 °C outside
    # and 8 °C brine while heating, COP 4.
    today = NOW.astimezone(dt_util.get_default_time_zone()).date()
    seconds = 12 * 3600
    entry.runtime_data.diary = [
        {
            "day": (today - timedelta(days=n)).isoformat(),
            "outdoor": 1.0,
            "run_seconds": seconds,
            "spread": {"weighted": 5.0 * seconds, "seconds": seconds},
            "energy": {"heat_heating": 40.0, "elec_heating": 10.0},
            "flow": {"weighted": 35.0 * seconds, "seconds": seconds},
            "outdoor_heating": {"weighted": 0.0, "seconds": seconds},
            "source_heating": {"weighted": 8.0 * seconds, "seconds": seconds},
        }
        for n in range(7, 0, -1)
    ]
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    await hass.async_block_till_done()

    found = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_efficiency_factor"
    )
    assert found
    factor = hass.states.get(found)
    # Carnot COP 305.65 / 24.5 = 12.48 with the brine (9.405 with the air).
    assert factor.attributes["month"]["value"] == pytest.approx(0.32)
    assert factor.attributes["source_signal"] == "source_temp"
    assert factor.attributes["source_temp"] == 8.0
    assert factor.attributes["field_reference"]["mean"] == 0.46


@pytest.mark.freeze_time(NOW)
async def test_look_back_again_for_new_meters(hass: HomeAssistant) -> None:
    """A meter added since the look-back (Reconfigure, a template's preferred
    counter): the next start looks back again by itself, as the button does;
    with unchanged meters it does not."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    await async_wait_recording_done(hass)
    entry = await setup(hass, with_outdoor=False)
    runtime = entry.runtime_data
    before = {
        p: runtime.marks.marks[p].as_dict() for p in (Period.SEASON, Period.TOTAL)
    }
    assert runtime._look_back_entities["elec_heating"] == ELEC_HEATING

    # As if the electricity meter had come in under Reconfigure.
    for period in before:
        runtime.marks.marks[period] = Totals()
    del runtime._look_back_entities["elec_heating"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    runtime = entry.runtime_data
    assert {p: runtime.marks.marks[p].as_dict() for p in before} == before
    assert runtime._look_back_entities["elec_heating"] == ELEC_HEATING

    with patch.object(type(runtime), "async_rebuild_history", autospec=True) as rebuild:
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    rebuild.assert_not_called()


RUNTIME = "sensor.hc_meters_hours_compressor_heating"
COMPRESSOR = "binary_sensor.hc_mode_compressor"


@pytest.mark.freeze_time(NOW)
async def test_runs_continuously_from_a_runtime_counter_without_starts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """P1P2MQTT: a run time counter in whole hours with state class
    measurement (no sum, so no change) and no start counter of heating. The
    look-back takes the step of the hourly maximum; the share counts, the
    starts stay unknown."""
    import_series(hass, HEAT_HEATING, mean=False)
    import_series(hass, ELEC_HEATING, mean=False)
    import_series(hass, OUTDOOR, mean=True)
    import_series(hass, FLOW, mean=True)
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC,
            has_sum=False,
            name=None,
            source="recorder",
            statistic_id=RUNTIME,
            unit_class=None,
            unit_of_measurement="h",
        ),
        [
            # Running all the time: one hour more each hour.
            StatisticData(
                start=FIRST_HOUR + timedelta(hours=i),
                mean=1000.5 + i,
                min=1000.0 + i,
                max=1001.0 + i,
            )
            for i in range(HOURS)
        ],
    )
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    # With decimals: the measured power needs a heat meter finer than 1 kWh.
    hass.states.async_set(HEAT_HEATING, "72.5", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    hass.states.async_set(FLOW, "30.0", TEMPERATURE)
    hass.states.async_set(COMPRESSOR, "on")
    hass.states.async_set(
        RUNTIME, "1072", {"unit_of_measurement": "h", "state_class": "measurement"}
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
                "flow_temp": FLOW,
                "compressor": COMPRESSOR,
                "runtime_heating": RUNTIME,
            }
        ),
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    below = hass.states.get(
        registry.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_continuous_below"
        )
    )
    # 71 hours at 1 °C (the first hour has no hour before it), all running.
    assert below.state == "2.0"
    assert below.attributes["days_from_statistics"] == 3
    (row,) = below.attributes["classes"]
    assert row["hours"] == 71
    assert row["share_percent"] == 100
    assert row["starts_per_day"] is None
    assert row["minutes_per_start"] is None
    # Measured power (power.py): every hour with 60 minutes of run time is a
    # full heating hour with 1 kWh; heating all the time, so no lower limit.
    assert row["full_hours"] == 71
    assert row["median_kw"] == 1.0
    assert below.attributes["measured_max_kw"] == 1.0
    assert below.attributes["measured_max_class"] == 0.0
    assert below.attributes["measured_min_kw"] is None
    assert below.attributes["measured_min_reason"] == "no_partial_load_hours"
    assert below.attributes["power_days_from_statistics"] == 3
    short = hass.states.get(
        registry.async_get_entity_id(
            "sensor", DOMAIN, f"{entry.entry_id}_short_runs_from"
        )
    )
    assert short.state == "unknown"
    assert short.attributes["reason"] == "too_few_hours"


async def test_analysis_from_cuts_the_seasons_and_the_diary(
    hass: HomeAssistant,
) -> None:
    """Option "analysis from" (issue #10): the seasons of the analyses start
    there at the earliest, and the diary of the analyses leaves the days
    before it out; the stored diary keeps them."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set(HEAT_HEATING, "72.0", ENERGY)
    hass.states.async_set(ELEC_HEATING, "18.0", ENERGY)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={"heat_heating": HEAT_HEATING, "elec_heating": ELEC_HEATING}
        ),
        options={"analysis_from": "2026-11-10"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    runtime = entry.runtime_data
    now = datetime(2026, 11, 17, 12, tzinfo=UTC)
    current, previous = runtime.seasons(now)
    start = datetime(2026, 11, 9, 23, tzinfo=UTC)  # local midnight 10.11.
    assert current == start
    assert previous == start  # no previous season after a fresh start
    runtime.diary = [
        {"day": "2026-11-09"},
        {"day": "2026-11-10"},
        {"day": "2026-11-11"},
    ]
    assert [e["day"] for e in runtime.analysis_diary()] == ["2026-11-10", "2026-11-11"]
    assert len(runtime.diary) == 3
    # Without the option: the seasons from July as ever.
    runtime.analysis_from = None
    current, previous = runtime.seasons(now)
    assert current == datetime(2026, 6, 30, 22, tzinfo=UTC)
    assert previous == datetime(2025, 6, 30, 22, tzinfo=UTC)
    assert runtime.analysis_diary() is runtime.diary


@pytest.mark.freeze_time(NOW)
async def test_base_prices_from_the_first_hour_with_data(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Issue #14: the savings jumped once after every restart. The base
    prices count from the first hour with data, which only the analysis
    finds; until it had run, they counted from the season start. Now the
    costs wait for the first analysis, and the hour is kept over restarts."""
    for statistic_id, mean in (
        (HEAT_HEATING, False),
        (ELEC_HEATING, False),
        (OUTDOOR, True),
    ):
        import_series(hass, statistic_id, mean=mean)
    await async_wait_recording_done(hass)
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.states.async_set(HEAT_HEATING, f"{HOURS:.1f}", ENERGY)
    hass.states.async_set(ELEC_HEATING, f"{HOURS / 4:.1f}", ENERGY)
    hass.states.async_set(OUTDOOR, "1.0", TEMPERATURE)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data=entry_data(
            entities={
                "heat_heating": HEAT_HEATING,
                "elec_heating": ELEC_HEATING,
                "outdoor_temp": OUTDOOR,
            }
        ),
        # 365 € a year: 1 € a day.
        options={"electricity_price": 30.0, "gas_price": 10.0, "gas_base_price": 365.0},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    savings = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_gas_savings_season"
    )
    # Before the first analysis: unknown, not the base price since July.
    assert hass.states.get(savings).state == "unknown"

    freezer.tick(timedelta(minutes=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    data_from = entry.runtime_data.data_from
    assert FIRST_HOUR <= data_from <= FIRST_HOUR + timedelta(hours=1)
    state = hass.states.get(savings)
    assert state.state != "unknown"
    # About three and a half days at 1 € (from July it would be about 195 €).
    base = state.attributes["gas_base_cost_eur"]
    assert 2 < base < 5

    # After a restart at once, before the analysis has run again.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.data_from == data_from
    assert entry.runtime_data.analysed_at is None
    assert hass.states.get(savings).attributes["gas_base_cost_eur"] == base
