"""Wärmewacht: efficiency and operating behaviour of a heat pump."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_UNAVAILABLE, Platform
from homeassistant.core import CALLBACK_TYPE, Event, HassJob, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType
from homeassistant.util.hass_dict import HassKey

from .adopt import (
    forget_offered_early,
    known_signals,
    own_match,
    preferred_entities,
    signals_to_adopt,
)
from .cards import async_setup_cards
from .const import (
    CONF_ENTITIES,
    CONF_HISTORY,
    CONF_KIND,
    CONF_KNOWN_SIGNALS,
    CONF_TEMPLATE,
    DOMAIN,
    KIND_GAS,
)
from .frontend_resource import async_register_card, async_unregister_card
from .gas_runtime import GasRuntime
from .model import Signal
from .profiles import RegistryEntry, find
from .rename import renamed_data, renamed_unique_id, sources
from .runtime import HeatPumpRuntime
from .services import async_setup_services
from .templates import TEMPLATES

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]
# A gas boiler has figures only.
GAS_PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.NUMBER, Platform.SENSOR]
ISSUES = (
    "missing_entity",
    "own_entity",
    "energy_unit",
    "counter_stuck",
    "source_unavailable",
    "outdoor_temp_stuck",
    "outdoor_temp_implausible",
    "flow_return_swapped",
    "activity_foreign",
    "compressor_text",
    "energy_stale",
    "source_changed",
    "flow_implausible",
    "flow_zero",
    "day_counter",
    "lifetime_counter",
)

type WaermewachtConfigEntry = ConfigEntry[HeatPumpRuntime]
type GasConfigEntry = ConfigEntry[GasRuntime]

# Renames come in bursts ("recreate entity IDs" of a device): the entries
# reload once, this long after the last one.
RENAME_RELOAD_DELAY = timedelta(seconds=3)
# The last retry of taking over new signals, for a source that comes up well
# after Home Assistant has started (an MQTT device waiting for its broker).
ADOPT_RETRY_DELAY = timedelta(minutes=10)
# Entries whose sources were renamed and which wait for that reload.
RENAMED: HassKey[set[str]] = HassKey(f"{DOMAIN}_renamed")
# A reload picks up the renamed sources; a disabled or unloaded entry reads
# them at its next setup.
RELOAD_STATES = (
    ConfigEntryState.LOADED,
    ConfigEntryState.SETUP_IN_PROGRESS,
    ConfigEntryState.SETUP_RETRY,
    ConfigEntryState.SETUP_ERROR,
)


def is_gas(entry: ConfigEntry) -> bool:
    """Whether the entry is a gas boiler (gas.py), not a heat pump."""
    return entry.data.get(CONF_KIND) == KIND_GAS


CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the actions, the cards and follow renamed sources (once, for
    all entries)."""
    async_setup_services(hass)
    _async_follow_renames(hass)
    await async_setup_cards(hass)
    return True


@callback
def _async_follow_renames(hass: HomeAssistant) -> None:
    """Follow source entities renamed in the entity registry.

    Home Assistant's own helpers listen per entry (helper_integration.py).
    One listener for all entries also sees entries that are reloading or
    failed to set up, and an id renamed again before the reload. The entry
    data changes at once; the reload follows when the burst is over.
    Removed entities are left to the repair issue "missing_entity".
    """
    waiting = hass.data.setdefault(RENAMED, set())
    cancel: CALLBACK_TYPE | None = None

    @callback
    def _reload(_now: datetime) -> None:
        nonlocal cancel
        cancel = None
        for entry_id in sorted(waiting):
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry is not None and entry.state in RELOAD_STATES:
                hass.config_entries.async_schedule_reload(entry_id)
        waiting.clear()

    @callback
    def _is_rename(data: er.EventEntityRegistryUpdatedData) -> bool:
        return data["action"] == "update" and "old_entity_id" in data

    @callback
    def _on_rename(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        nonlocal cancel
        old: str = event.data["old_entity_id"]  # type: ignore[typeddict-item]
        new = event.data["entity_id"]
        for entry in hass.config_entries.async_entries(DOMAIN):
            used = sources(entry.data)
            if old not in used:
                continue
            if new in used:
                # Two sources would become one entity: leave it to the user.
                _LOGGER.warning(
                    "%s: %s was renamed to %s, which is already a source; "
                    "please reconfigure",
                    entry.title,
                    old,
                    new,
                )
                continue
            changes: dict[str, Any] = {"data": renamed_data(entry.data, old, new)}
            unique_id = renamed_unique_id(entry.unique_id, old, new)
            if unique_id and not hass.config_entries.async_entry_for_domain_unique_id(
                DOMAIN, unique_id
            ):
                changes["unique_id"] = unique_id
            if entry.state is ConfigEntryState.LOADED and isinstance(
                entry.runtime_data, HeatPumpRuntime
            ):
                entry.runtime_data.follow_rename(old, new)
            waiting.add(entry.entry_id)
            hass.config_entries.async_update_entry(entry, **changes)
            _LOGGER.info("%s: source %s renamed to %s", entry.title, old, new)
        if waiting:
            if cancel is not None:
                cancel()
            cancel = async_call_later(
                hass,
                RENAME_RELOAD_DELAY,
                HassJob(_reload, "waermewacht_renamed", cancel_on_shutdown=True),
            )

    hass.bus.async_listen(
        er.EVENT_ENTITY_REGISTRY_UPDATED, _on_rename, event_filter=_is_rename
    )


async def async_setup_entry(hass: HomeAssistant, entry: WaermewachtConfigEntry) -> bool:
    """Set up one heat pump or gas boiler."""
    # Here rather than in async_setup: after removing and adding the
    # integration again, async_setup does not run before the next restart.
    if getattr(hass, "http", None) is not None:
        await async_register_card(hass)
    if is_gas(entry):
        return await _async_setup_gas(hass, entry)
    _remove_retired_entities(hass, entry)
    moved = _adopt_new_signals(hass, entry)
    runtime = HeatPumpRuntime(hass, entry, moved)
    await runtime.async_start()
    entry.runtime_data = runtime

    async def _async_on_stop(event: Event) -> None:
        await runtime.async_stop()

    # Write the books when Home Assistant shuts down: a restart in the middle
    # of a run then continues it instead of counting a new start.
    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_on_stop)
    )
    # Options or entities changed: reload.
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    _retry_adoption(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # The past into the statistics of the energy sensors (now registered),
    # once per sensor: at the setup, and for a sensor that appears later.
    runtime.spawn(runtime.async_import_history(), "import_history", background=True)
    return True


# Entities a heat pump entry no longer has (key after "<entry id>_").
# "restart_comparison": button "Restart efficiency comparison", until 0.6.7;
# the comparison takes the heating curve out itself since (health 4.1a).
RETIRED_KEYS = (("button", "restart_comparison"),)


@callback
def _remove_retired_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop retired entities from the registry, else they stay behind as
    "no longer provided"."""
    registry = er.async_get(hass)
    for domain, key in RETIRED_KEYS:
        if entity_id := registry.async_get_entity_id(
            domain, DOMAIN, f"{entry.entry_id}_{key}"
        ):
            registry.async_remove(entity_id)


async def _async_setup_gas(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    runtime = GasRuntime(hass, entry)
    entry.runtime_data = runtime
    await runtime.async_start()
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, GAS_PLATFORMS)
    return True


@callback
def _retry_adoption(hass: HomeAssistant, entry: WaermewachtConfigEntry) -> None:
    """Take over new signals again once the sources are up.

    A source that sets up after Wärmewacht (bosch_homecom waits for the
    cloud, an MQTT source for its broker) still has no usable entities when
    the entry starts, so nothing of it is found; the next restart runs the
    same race. Retried when Home Assistant has started and once more after
    ADOPT_RETRY_DELAY. Taking something over updates the entry, and the update
    listener reloads it; a counter moved here is safe because the books name
    the entity they read (runtime, counter_entities)."""

    @callback
    def _retry(_: Any = None) -> None:
        if entry.state is ConfigEntryState.LOADED:
            _adopt_new_signals(hass, entry)

    entry.async_on_unload(async_at_started(hass, _retry))
    entry.async_on_unload(
        async_call_later(
            hass,
            ADOPT_RETRY_DELAY,
            HassJob(_retry, "waermewacht_adopt", cancel_on_shutdown=True),
        )
    )


def _adopt_new_signals(
    hass: HomeAssistant, entry: WaermewachtConfigEntry
) -> set[Signal]:
    """Take over signals the template learned since the entry was set up and
    move counters to the form the template prefers now (adopt.py); before the
    runtime starts, so no reload is needed. Returns the moved signals."""
    template = TEMPLATES.get(entry.data.get(CONF_TEMPLATE) or "")
    if template is None:
        return set()
    configured: dict[str, str] = dict(entry.data.get(CONF_ENTITIES) or {})
    history: dict[str, list[str]] = dict(entry.data.get(CONF_HISTORY) or {})
    known = entry.data.get(CONF_KNOWN_SIGNALS)
    registry = er.async_get(hass)
    entries = [
        RegistryEntry(
            e.entity_id,
            e.platform,
            e.unique_id,
            e.original_name,
            usable=e.disabled_by is None
            and (state := hass.states.get(e.entity_id)) is not None
            and state.state != STATE_UNAVAILABLE,
            unavailable=e.disabled_by is None
            and (shown := hass.states.get(e.entity_id)) is not None
            and shown.state == STATE_UNAVAILABLE,
        )
        for e in registry.entities.values()
        if e.platform == template.platform
    ]
    added: dict[str, str] = {}
    moved: dict[str, str] = {}
    if (match := own_match(find(template, entries), configured)) is not None:
        todo = signals_to_adopt(template.signals, known, configured)
        added = {s.value: match.entities[s] for s in todo if s in match.entities}
        moved = preferred_entities(match, configured)
        for key in moved:
            history.pop(configured[key], None)
        for key, entity_id in {**added, **moved}.items():
            if aliases := match.history.get(Signal(key)):
                history[entity_id] = aliases
    entities = {**configured, **added, **moved}
    # Signals not found (yet) stay unknown: taken over once the source has them.
    now_known = known_signals(template.signals, known, entities)
    if not added and not moved and known == now_known:
        return set()
    if added:
        _LOGGER.info("Taking over new signals of %s: %s", template.label, added)
    if moved:
        _LOGGER.info(
            "Moving to the preferred counters of %s: %s", template.label, moved
        )
    data = {**entry.data, CONF_ENTITIES: entities, CONF_KNOWN_SIGNALS: now_known}
    if history != (entry.data.get(CONF_HISTORY) or {}):
        data[CONF_HISTORY] = history
    hass.config_entries.async_update_entry(entry, data=data)
    return {Signal(key) for key in moved}


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """1.2: forget the known signals a template offered before its source
    delivered them (adopt.OFFERED_EARLY), so they are taken over."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        data = dict(entry.data)
        known = forget_offered_early(
            data.get(CONF_TEMPLATE),
            data.get(CONF_KNOWN_SIGNALS),
            data.get(CONF_ENTITIES) or {},
        )
        if known is not None:
            data[CONF_KNOWN_SIGNALS] = known
        hass.config_entries.async_update_entry(entry, data=data, minor_version=2)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: WaermewachtConfigEntry
) -> None:
    if entry.entry_id in hass.data.get(RENAMED, ()):
        return  # renamed sources: the reload follows the burst
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: WaermewachtConfigEntry
) -> bool:
    """Unload; the runtime writes its state for the next setup."""
    platforms = GAS_PLATFORMS if is_gas(entry) else PLATFORMS
    unloaded = await hass.config_entries.async_unload_platforms(entry, platforms)
    if unloaded:
        await entry.runtime_data.async_stop()
    return unloaded


async def async_remove_entry(
    hass: HomeAssistant, entry: WaermewachtConfigEntry
) -> None:
    """Delete the stored books and the repair issues of the entry; with the
    last entry the card resource, too."""
    if not any(
        other.entry_id != entry.entry_id
        for other in hass.config_entries.async_entries(DOMAIN)
    ):
        await async_unregister_card(hass)
    if is_gas(entry):
        # Only the readings by hand are stored; no repair issues.
        await GasRuntime(hass, entry).async_remove()
        return
    await HeatPumpRuntime(hass, entry).async_remove()
    for key in ISSUES:
        ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_{key}")
