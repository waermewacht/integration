"""Vaillant (mypyllant) with a heat meter and an electricity meter of one's
own and the energy manager state (issue #25): the hours are booked from the
statistics, split by the mode the meters rose in live. All values are made
up."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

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
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.waermewacht.const import (
    CONF_ENTITIES,
    CONF_NAME,
    CONF_TEMPLATE,
    DOMAIN,
)
from custom_components.waermewacht.energy import Kind
from custom_components.waermewacht.model import Mode, Signal

from .conftest import ENERGY

HEAT = "sensor.wmz_total_energy"
ELEC = "sensor.shelly_wp_total_energy"
STATE = "sensor.home_energy_manager_state"
NOW = datetime(2026, 1, 15, 6, 10, 30, tzinfo=UTC)
FIRST = datetime(2026, 1, 15, 3, 0, tzinfo=UTC)
WATCHED = datetime(2026, 1, 15, 7, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    recorder_mock: Recorder, enable_custom_integrations: None
) -> None:
    """The recorder must be set up before `hass` (listed first)."""


def write_sums(hass: HomeAssistant, statistic_id: str, sums: list[float]) -> None:
    """Hourly sums in kWh from FIRST on, as the recorder keeps them."""
    async_import_statistics(
        hass,
        StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=None,
            source="recorder",
            statistic_id=statistic_id,
            unit_class="energy",
            unit_of_measurement="kWh",
        ),
        [
            StatisticData(start=FIRST + timedelta(hours=n), sum=total)
            for n, total in enumerate(sums)
        ],
    )


async def move(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, to: datetime
) -> None:
    await hass.async_block_till_done()
    freezer.move_to(to)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.freeze_time(NOW)
async def test_common_meters_split_by_the_energy_manager_state(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    # 03:00 to 06:00 UTC: 3 kWh heat for 1 kWh electricity per hour.
    write_sums(hass, HEAT, [3.0, 6.0, 9.0])
    write_sums(hass, ELEC, [1.0, 2.0, 3.0])
    await async_wait_recording_done(hass)
    hass.states.async_set(HEAT, "1000.0", ENERGY)
    hass.states.async_set(ELEC, "300.0", ENERGY)
    hass.states.async_set(STATE, "HEATING")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WP",
        data={
            CONF_NAME: "WP",
            CONF_TEMPLATE: "mypyllant",
            CONF_ENTITIES: {"heat_total": HEAT, "elec_total": ELEC, "activity": STATE},
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    runtime = entry.runtime_data
    assert runtime.hourly
    assert runtime._shared == [Signal.HEAT_TOTAL, Signal.ELEC_TOTAL]
    assert runtime.booked_until == FIRST + timedelta(hours=3)

    # 07:00-08:00 UTC: heating, a hot water charge from 07:20 to 07:50.
    steps = [
        (5, HEAT, "1000.5"),
        (5, ELEC, "300.15"),
        (15, HEAT, "1001.0"),
        (15, ELEC, "300.3"),
        (20, STATE, "DHW"),
        (30, HEAT, "1002.5"),
        (30, ELEC, "300.8"),
        (45, HEAT, "1004.0"),
        (45, ELEC, "301.3"),
        (50, STATE, "HEATING"),
    ]
    for minute, entity_id, state in steps:
        await move(hass, freezer, WATCHED + timedelta(minutes=minute))
        hass.states.async_set(entity_id, state, ENERGY if entity_id != STATE else {})
    await hass.async_block_till_done()
    shares = runtime.mode_shares[WATCHED]
    assert shares[Signal.HEAT_TOTAL] == {
        Mode.HEATING: pytest.approx(1.0),
        Mode.DHW: pytest.approx(3.0),
    }
    assert shares[Signal.ELEC_TOTAL] == {
        Mode.HEATING: pytest.approx(0.3),
        Mode.DHW: pytest.approx(1.0),
    }

    # The statistics of 06:00 (nothing) and 07:00 are written; booked at 08:02.
    write_sums(hass, HEAT, [3.0, 6.0, 9.0, 9.0, 13.0])
    write_sums(hass, ELEC, [1.0, 2.0, 3.0, 3.0, 4.3])
    await async_wait_recording_done(hass)
    await move(hass, freezer, datetime(2026, 1, 15, 8, 2, 0, tzinfo=UTC))
    await async_wait_recording_done(hass)
    await hass.async_block_till_done()

    assert runtime.booked_until == WATCHED + timedelta(hours=1)
    totals = runtime.totals
    assert totals.get(Kind.HEAT, Mode.HEATING) == pytest.approx(1.0)
    assert totals.get(Kind.HEAT, Mode.DHW) == pytest.approx(3.0)
    assert totals.get(Kind.ELEC, Mode.HEATING) == pytest.approx(0.3)
    assert totals.get(Kind.ELEC, Mode.DHW) == pytest.approx(1.0)
    # Kept for reports (it splits something), stored with the history.
    assert WATCHED in runtime.mode_shares
    stored = runtime.history_dict()["mode_shares"]
    assert stored[WATCHED.isoformat()]["heat_total"] == {"heating": 1.0, "dhw": 3.0}
