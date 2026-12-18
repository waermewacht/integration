"""The oil form offers litre counters of every device class a fuel counter
uses: volume, and gas (Fuel Ledger counts its litres as gas)."""

from __future__ import annotations

from custom_components.waermewacht.config_flow import gas_schema


def _counter_filters(oil: bool) -> list[dict]:
    schema = gas_schema({}, oil=oil)
    selector = next(v for k, v in schema.schema.items() if str(k) == "gas_total")
    return selector.config["filter"]


def test_oil_counter_also_of_device_class_gas() -> None:
    classes = {f["device_class"][0] for f in _counter_filters(oil=True)}
    assert classes == {"energy", "volume", "gas"}
    assert all("L" in f["unit_of_measurement"] for f in _counter_filters(oil=True))


def test_gas_counter_filter_unchanged() -> None:
    classes = {f["device_class"][0] for f in _counter_filters(oil=False)}
    assert classes == {"gas", "energy"}
