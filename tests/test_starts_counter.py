"""Start counters that count no starts (simon42 PN 98301): the forms refuse
a temperature, a pressure, energy or time as starts.

Units and classes of the real counters are those of tests/fixtures.
"""

from __future__ import annotations

import pytest
from homeassistant.core import State

from custom_components.waermewacht.entity import not_a_count


@pytest.mark.parametrize(
    "attributes",
    [
        # EMS-ESP, Bosch/Buderus, ViCare, ESPHome Ecodan: no unit at all.
        {"state_class": "total_increasing"},
        # P1P2MQTT, Stiebel ISG: not even a state class.
        {},
        # Bosch HomeCom, F1p, Lambda, Luxtronik: a word as unit.
        {"unit_of_measurement": "starts", "state_class": "total_increasing"},
        {"unit_of_measurement": "Times", "state_class": "measurement"},
        {"unit_of_measurement": "cycles", "state_class": "total_increasing"},
        {"unit_of_measurement": "∑", "state_class": "total_increasing"},
    ],
)
def test_real_start_counters_pass(attributes: dict[str, str]) -> None:
    assert not_a_count(State("sensor.starts", "1503", attributes)) is None


@pytest.mark.parametrize(
    ("attributes", "shown"),
    [
        # The case of PN 98301: luxtronik2 compressor_heating_temperature.
        (
            {
                "unit_of_measurement": "°C",
                "device_class": "temperature",
                "state_class": "measurement",
            },
            "°C",
        ),
        ({"unit_of_measurement": "bar", "device_class": "pressure"}, "bar"),
        ({"unit_of_measurement": "kWh", "device_class": "energy"}, "kWh"),
        # Wolf "burner hours run": a unit of time without a device class.
        ({"unit_of_measurement": "h", "state_class": "total_increasing"}, "h"),
        ({"unit_of_measurement": "%"}, "%"),
        # A device class without a unit still says what it measures.
        ({"device_class": "duration"}, "duration"),
    ],
)
def test_measured_quantities_are_no_count(
    attributes: dict[str, str], shown: str
) -> None:
    assert not_a_count(State("sensor.other", "50", attributes)) == shown
