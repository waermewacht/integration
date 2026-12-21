"""Wolf CHA via Wolf SmartSet (`wolflink`): found by the template, electricity
from a meter of one's own; "ein"/"aus" as the compressor state (issue #20)."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from custom_components.waermewacht.const import CONF_ENTITIES, CONF_TEMPLATE, DOMAIN

from .conftest import ENERGY, form_input

SYSTEM = "123456"  # made up
HEAT = "sensor.warmepumpe_energiemenge_hz"
HEAT_DHW = "sensor.warmepumpe_energiemenge_ww"
FREQUENCY = "sensor.warmepumpe_verdichterfrequenz"
MODE = "sensor.warmepumpe_betriebsart_heizgerat"
METER = "sensor.shelly_wp_energy"


def add_wolflink(hass: HomeAssistant) -> None:
    """Registry entries and states as wolflink creates them (values made up)."""
    registry = er.async_get(hass)
    for parameter_id, object_id, state, attributes in (
        ("27005900001", "warmepumpe_energiemenge_hz", "8421", ENERGY),
        ("27006000001", "warmepumpe_energiemenge_ww", "1876", ENERGY),
        (
            "27004800001",
            "warmepumpe_verdichterfrequenz",
            "0",
            {"unit_of_measurement": "Hz", "device_class": "frequency"},
        ),
        ("27005000001", "warmepumpe_betriebsart_heizgerat", "standby", {}),
        # Power only: no electricity counter of Wolf's own.
        (
            "27004900001",
            "warmepumpe_leistungsaufnahme_wp_ehz",
            "0.0",
            {"unit_of_measurement": "kW", "device_class": "power"},
        ),
    ):
        entry = registry.async_get_or_create(
            "sensor",
            "wolflink",
            f"{SYSTEM}:{parameter_id}",
            suggested_object_id=object_id,
        )
        hass.states.async_set(entry.entity_id, state, attributes)


async def test_wolf_is_found_and_takes_a_meter_of_ones_own(hass: HomeAssistant) -> None:
    add_wolflink(hass)
    hass.states.async_set(METER, "512.3", ENERGY)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["description_placeholders"]["found"] == "1"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "WP", "source": f"wolf:{SYSTEM}"}
    )
    assert result["step_id"] == "entities"
    shown = {str(k) for k in result["data_schema"].schema}
    assert {"heating", "dhw", "operation", "more"} <= shown
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        form_input(
            result,
            heating={"heat_heating": HEAT},
            dhw={"heat_dhw": HEAT_DHW},
            operation={"compressor": FREQUENCY, "activity": MODE},
            more={"elec_total": METER},
        ),
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_TEMPLATE] == "wolf"
    assert result["data"][CONF_ENTITIES]["elec_total"] == METER
    assert result["result"].unique_id == f"wolf:{SYSTEM}"


async def test_compressor_ein_aus_is_no_status_text(hass: HomeAssistant) -> None:
    """The list sensor "Verdichter" reports "ein"/"aus" (wolflink STATES):
    the setup took it for a status text before."""
    hass.states.async_set("sensor.verdichter", "aus")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "WP", "source": "manual"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "heating": {},
            "dhw": {},
            "cooling": {},
            "operation": {"compressor": "sensor.verdichter"},
            "measurements": {},
            "activity_parts": {},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
