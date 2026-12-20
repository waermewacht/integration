"""Base entity: one device per heat pump (config entry), updated by the runtime."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_UNIT_OF_MEASUREMENT,
    PERCENTAGE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, VERSION
from .counter import UNIT_FACTORS
from .model import HEAT_SIGNALS, Signal
from .write_gate import WriteGate, shown

if TYPE_CHECKING:
    from . import WaermewachtConfigEntry
    from .runtime import HeatPumpRuntime


def unusable_energy_unit(state: State) -> bool:
    """An energy counter whose unit is not Wh, kWh or MWh. One that never had
    a value (unknown or unavailable, no unit yet) is not: a Riemann sum such
    as the cooling totals of HeishaMon takes its unit from its source only
    with the first value (issue #13: a heat pump that never cooled). It is
    counted once it reports one; non-numeric states are not read anyway."""
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if unit is None and state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
        return False
    return unit not in UNIT_FACTORS


# Units of measured quantities: no count of starts has one. Real start
# counters have no device class and no unit or a word as unit ("starts",
# "Times", "cycles", "∑"; tests/fixtures). The starts fields take any sensor,
# so a compressor temperature in °C could be chosen (simon42 PN 98301).
PHYSICAL_UNITS = frozenset(
    {
        PERCENTAGE,
        *(
            unit.value
            for units in (
                UnitOfElectricCurrent,
                UnitOfElectricPotential,
                UnitOfEnergy,
                UnitOfFrequency,
                UnitOfPower,
                UnitOfPressure,
                UnitOfTemperature,
                UnitOfTime,
                UnitOfVolume,
                UnitOfVolumeFlowRate,
            )
            for unit in units
        ),
    }
)


def not_a_count(state: State) -> str | None:
    """What shows that a state is no count of starts (its unit, else its
    device class), or None if it may be one."""
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    device_class = state.attributes.get(ATTR_DEVICE_CLASS)
    if device_class:
        return str(unit or device_class)
    if unit in PHYSICAL_UNITS:
        return str(unit)
    return None


def own_entities(hass: HomeAssistant, entity_ids: Iterable[str]) -> list[str]:
    """Those of Wärmewacht itself: an entry reading one would read its own
    results (seen 2026-11: standby electricity mapped to the entry's own
    standby sensor). The forms refuse them; older entries ignore them."""
    registry = er.async_get(hass)
    return sorted(
        entity_id
        for entity_id in set(entity_ids)
        if (entry := registry.async_get(entity_id)) is not None
        and entry.platform == DOMAIN
    )


def heat_platforms(
    hass: HomeAssistant, entities: Mapping[str, str]
) -> list[str | None]:
    """The platform of each mapped heat meter of the heat pump (per mode and
    the common one), None when not in the registry (profiles.adds_aux_heat)."""
    registry = er.async_get(hass)
    return [
        entry.platform if (entry := registry.async_get(entity_id)) else None
        for signal in (*HEAT_SIGNALS.values(), Signal.HEAT_TOTAL)
        if (entity_id := entities.get(signal))
    ]


class HeatPumpEntity(Entity):
    """An entity of the Wärmewacht device of one heat pump."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: WaermewachtConfigEntry, key: str) -> None:
        self.runtime: HeatPumpRuntime = entry.runtime_data
        self._write_gate = WriteGate()
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Wärmewacht",
            sw_version=VERSION,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self.runtime.add_listener(self._async_runtime_update))

    @callback
    def _async_runtime_update(self) -> None:
        """Write when something new is shown; counter attributes alone at
        most every quarter of an hour (each write is a recorder row)."""
        state = (
            self.available,
            self.state,
            getattr(self, "last_reset", None),
            self.icon,
        )
        if self._write_gate.due(
            shown(state, self.extra_state_attributes), dt_util.utcnow().timestamp()
        ):
            self.async_write_ha_state()
