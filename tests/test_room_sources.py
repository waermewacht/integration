"""Reading a room from thermostat states (run locally and in CI)."""

from __future__ import annotations

import pytest
from homeassistant.core import State

from custom_components.waermewacht.room_sources import (
    RoomSources,
    climate_valve,
    read_room,
)

VTHERM = "climate.living_vtherm"
TRV = "climate.living_trvzb"


def _reader(*states: State):
    by_id = {state.entity_id: state for state in states}
    return by_id.get


def test_versatile_thermostat_valve_open_percent() -> None:
    """Versatile Thermostat driving the valve itself (over_valve, or
    over_climate with valve regulation such as a Sonoff TRVZB) reports
    valve_open_percent on its climate: that is the room's valve, no share."""
    vtherm = State(
        VTHERM,
        "heat",
        {
            "current_temperature": 20.5,
            "temperature": 21.0,
            "hvac_action": "heating",
            "valve_open_percent": 40,
        },
    )
    assert climate_valve(vtherm.attributes) == 40
    reading = read_room(_reader(vtherm), RoomSources(climates=[VTHERM]), None)
    assert reading.valve == pytest.approx(40)
    assert reading.valve_from == [VTHERM]
    assert reading.share is False


def test_versatile_thermostat_closed_valve_is_no_share() -> None:
    """An open percent of 0 is a closed valve, not a missing one."""
    vtherm = State(
        VTHERM,
        "heat",
        {"current_temperature": 21.5, "temperature": 21.0, "valve_open_percent": 0},
    )
    reading = read_room(_reader(vtherm), RoomSources(climates=[VTHERM]), None)
    assert reading.valve == 0
    assert reading.share is False


def test_trv_beside_versatile_thermostat_takes_no_share() -> None:
    """The TRVZB's own climate in the same room reports only whether it heats;
    the Versatile Thermostat's valve counts and the share stays off."""
    vtherm = State(
        VTHERM,
        "heat",
        {"current_temperature": 20.5, "temperature": 21.0, "valve_open_percent": 25},
    )
    trv = State(
        TRV,
        "heat",
        {"current_temperature": 20.8, "temperature": 24.0, "hvac_action": "heating"},
    )
    sources = RoomSources(climates=[VTHERM, TRV])
    reading = read_room(_reader(vtherm, trv), sources, None)
    assert reading.valve == pytest.approx(25)
    assert reading.share is False


def test_versatile_thermostat_without_valve_regulation_gives_share() -> None:
    """over_climate without valve regulation has no valve_open_percent: the
    heating share stands in, as for any thermostat without a valve."""
    vtherm = State(
        VTHERM,
        "heat",
        {"current_temperature": 20.5, "temperature": 21.0, "hvac_action": "heating"},
    )
    reading = read_room(_reader(vtherm), RoomSources(climates=[VTHERM]), None)
    assert reading.valve == 100
    assert reading.share is True
