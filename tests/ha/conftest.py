"""Fixtures for Home Assistant tests.

The harness is Home Assistant's pytest-homeassistant; the job "compat" (Home
Assistant 2026.4, older than that package) runs the discontinued
pytest-homeassistant-custom-component instead, made importable under the new
name below. Both need Linux (fcntl). Without either (local Windows
development) these tests are not collected; CI runs them.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from typing import Any

import pytest

from custom_components.waermewacht.const import CONF_ENTITIES, CONF_NAME, CONF_TEMPLATE

HEAT_HEATING = "sensor.boiler_nrgheat"
ELEC_HEATING = "sensor.boiler_meterheat"
HEAT_DHW = "sensor.boiler_dhw_nrg"
ELEC_DHW = "sensor.boiler_dhw_meter"
COMPRESSOR = "binary_sensor.boiler_hpcompon"
ACTIVITY = "sensor.boiler_hpactivity"
FLOW = "sensor.boiler_hptc1"
RETURN = "sensor.boiler_hptc0"

ENTITIES = {
    "heat_heating": HEAT_HEATING,
    "elec_heating": ELEC_HEATING,
    "heat_dhw": HEAT_DHW,
    "elec_dhw": ELEC_DHW,
    "compressor": COMPRESSOR,
    "activity": ACTIVITY,
    "flow_temp": FLOW,
    "return_temp": RETURN,
}
ENERGY = {
    "unit_of_measurement": "kWh",
    "device_class": "energy",
    "state_class": "total_increasing",
}
TEMPERATURE = {"unit_of_measurement": "°C", "device_class": "temperature"}


def entry_data(**changes: Any) -> dict[str, Any]:
    return {
        CONF_NAME: "WP",
        CONF_TEMPLATE: "ems_esp",
        CONF_ENTITIES: dict(ENTITIES),
        **changes,
    }


def form_input(result: Any, **sections: dict[str, str]) -> dict[str, Any]:
    """Input for the entity form: every section it shows, empty unless given
    (a template's form shows only the sections with finds and "more")."""
    shown = {str(key): {} for key in result["data_schema"].schema}
    assert set(sections) <= set(shown), set(sections) - set(shown)
    return {**shown, **sections}


# The harness modules the tests import; same names in both packages.
HARNESS_MODULES = (
    "",
    ".common",
    ".test_util",
    ".test_util.aiohttp",
    ".components",
    ".components.recorder",
    ".components.recorder.common",
)
if (
    importlib.util.find_spec("pytest_homeassistant") is None
    and importlib.util.find_spec("pytest_homeassistant_custom_component") is not None
):
    for _suffix in HARNESS_MODULES:
        try:
            _module = importlib.import_module(
                "pytest_homeassistant_custom_component" + _suffix
            )
        except ImportError:
            continue  # not in this version; a test importing it fails visibly
        sys.modules["pytest_homeassistant" + _suffix] = _module

if "pytest_homeassistant" not in sys.modules and (
    importlib.util.find_spec("pytest_homeassistant") is None
):
    collect_ignore_glob = ["test_*.py"]
else:

    @pytest.fixture(autouse=True)
    def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
        """Allow loading custom_components/waermewacht in every test."""
