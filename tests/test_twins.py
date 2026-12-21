"""A second entry for the same heat pump (waermewacht#25)."""

from __future__ import annotations

from custom_components.waermewacht.twins import (
    base_unique_id,
    free_unique_id,
    main_meter,
)


def test_main_meter() -> None:
    assert main_meter({"elec_total": "sensor.e", "heat_total": "sensor.h"}) == (
        "sensor.h"
    )
    assert main_meter({"heat_heating": None, "elec_heating": "sensor.e"}) == "sensor.e"
    assert main_meter({"compressor": "binary_sensor.c"}) == "binary_sensor.c"
    assert main_meter({"flow_temp": "sensor.t"}) is None


def test_unique_ids() -> None:
    assert free_unique_id("mypyllant:home", set()) == "mypyllant:home"
    taken = {"mypyllant:home", None}
    assert free_unique_id("mypyllant:home", taken) == "mypyllant:home#2"
    taken.add("mypyllant:home#2")
    assert free_unique_id("mypyllant:home", taken) == "mypyllant:home#3"
    assert base_unique_id("mypyllant:home#3") == "mypyllant:home"
    assert base_unique_id("sensor.heat") == "sensor.heat"
    assert base_unique_id(None) is None
