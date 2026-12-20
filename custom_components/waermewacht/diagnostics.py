"""Diagnostics download: mapping, counter events, run and energy summary.

No personal data: the entry name is left out; entity ids, energy totals and
run counts describe the installation, not the household.

`source_entities` lists every entity of the devices behind the mapping
(platform, unique id, unit, state), so a user of another maker can send what
a new template needs. Serial numbers and entry ids are masked (anonymize.py);
device names and areas are left out.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from . import GasConfigEntry, WaermewachtConfigEntry, is_gas
from .anonymize import Masker
from .const import CONF_ENTITIES, CONF_TEMPLATE
from .duty import duty_attributes
from .heat_load import heat_load_as_dict
from .heating_curve import flow_curve_as_dict
from .periods import Period


def _source_entities(
    hass: HomeAssistant, entity_ids: set[str], mask: Masker
) -> dict[str, Any]:
    """Devices behind the mapped entities and all their entities, masked."""
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    entries = [e for i in sorted(entity_ids) if (e := entities.async_get(i))]
    device_ids = {e.device_id for e in entries if e.device_id}
    chosen = {e.entity_id: e for e in entries}
    for device_id in sorted(device_ids):
        for entry in er.async_entries_for_device(
            entities, device_id, include_disabled_entities=True
        ):
            chosen[entry.entity_id] = entry
    result = []
    for entity_id in sorted(chosen):
        entry = chosen[entity_id]
        state = hass.states.get(entity_id)
        attributes = state.attributes if state else {}
        result.append(
            {
                "entity_id": mask(entity_id),
                "unique_id": mask(entry.unique_id),
                "platform": entry.platform,
                "disabled_by": entry.disabled_by,
                "device_class": entry.original_device_class
                or attributes.get("device_class"),
                "unit": attributes.get("unit_of_measurement"),
                "state_class": attributes.get("state_class"),
                # Readings and times as they are; other text masked like ids
                # (a bare number or a text state may carry a serial).
                "state": mask.state(
                    state.state,
                    measured=bool(
                        attributes.get("unit_of_measurement")
                        or attributes.get("state_class")
                    ),
                )
                if state
                else None,
            }
        )
    models = []
    for device_id in sorted(device_ids):
        if device := devices.async_get(device_id):
            models.append(
                {
                    "manufacturer": device.manufacturer,
                    "model": device.model,
                    "model_id": mask(device.model_id),
                    "sw_version": device.sw_version,
                    "hw_version": device.hw_version,
                }
            )
    return {"devices": models, "entities": result}


def _gas_diagnostics(hass: HomeAssistant, entry: GasConfigEntry) -> dict[str, Any]:
    """A gas boiler: mapping, units and the result of the last analysis."""
    runtime = entry.runtime_data
    mask = Masker()
    configured: dict[str, str] = dict(entry.data.get(CONF_ENTITIES) or {})
    states = {}
    for key, entity_id in configured.items():
        state = hass.states.get(entity_id)
        states[key] = (
            None
            if state is None
            else {
                "unit": state.attributes.get("unit_of_measurement"),
                "device_class": state.attributes.get("device_class"),
                "state_class": state.attributes.get("state_class"),
            }
        )
    analysis = runtime.analysis
    result: dict[str, Any] | None = None
    if analysis is not None:
        load = heat_load_as_dict(analysis.heat_load)
        load.pop("weeks")
        result = {
            "start": analysis.start.isoformat(),
            "end": analysis.end.isoformat(),
            "gas_days": analysis.gas_days,
            "dhw_method": analysis.split.method,
            "summer_days": analysis.split.summer_days,
            "dhw_share": analysis.dhw_share,
            "degree_days_counted": analysis.degree_days.days_counted,
            "heat_load": load,
            "flow": None
            if analysis.flow is None
            else flow_curve_as_dict(analysis.flow),
            "flow_reason": analysis.flow_reason,
            "flow_selection": analysis.flow_selection,
        }
    return {
        "config": {
            "kind": "gas",
            "fuel": runtime.fuel,
            "flow_in_circuit": runtime.flow_in_circuit,
            "from_burner": runtime.from_burner,
            "entities": {k: mask(v) for k, v in configured.items()},
            "options": dict(entry.options),
        },
        "states": states,
        "problem": runtime.problem,
        "analysed_at": runtime.analysed_at.isoformat() if runtime.analysed_at else None,
        "hours_implausible": runtime.hours_implausible,
        "analysis": result,
        "readings": {
            "unit": runtime.manual_unit,
            "count": len(runtime.readings),
            "first": runtime.readings[0].at.isoformat() if runtime.readings else None,
            "last": runtime.readings[-1].at.isoformat() if runtime.readings else None,
            "refills": len(runtime.refills),
        }
        if runtime.manual
        else None,
        "source": _source_entities(hass, set(configured.values()), mask),
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: WaermewachtConfigEntry
) -> dict[str, Any]:
    if is_gas(entry):
        return _gas_diagnostics(hass, entry)  # type: ignore[arg-type]
    runtime = entry.runtime_data
    now = dt_util.utcnow()
    # One masker for the whole download: the same id gets the same fake.
    mask = Masker()
    template = runtime.template
    states = {}
    for signal, entity_id in runtime.entities.items():
        state = hass.states.get(entity_id)
        states[signal.value] = (
            None
            if state is None
            else {
                "state": state.state,
                "unit": state.attributes.get("unit_of_measurement"),
                "state_class": state.attributes.get("state_class"),
            }
        )
    month = runtime.energy(Period.MONTH)
    return {
        "config": {
            "template": entry.data.get(CONF_TEMPLATE),
            "entities": {
                k: mask(v) for k, v in (entry.data.get(CONF_ENTITIES) or {}).items()
            },
            "options": dict(entry.options),
        },
        # How the template books (beta sources: confirm the day change etc.).
        "booking": {
            "day_values": template.day_values,
            "day_timezone": str(template.day_timezone)
            if template.day_timezone
            else None,
            "previous_day": template.previous_day,
            "hourly_statistics": runtime.hourly,
            "booked_until": runtime.booked_until.isoformat()
            if runtime.booked_until
            else None,
            "statistic_ids": {
                s.value: mask(i) for s, i in runtime._statistic_ids.items()
            },
            "heat_modes": sorted(m.value for m in runtime.heat_modes),
            # Common meters of an hourly source watched live per mode, and
            # the hours whose shares are kept (issue #25).
            "watched_per_mode": [s.value for s in runtime._shared],
            "mode_share_hours": len(runtime.mode_shares),
            # When each counter last changed: shows when day values jump.
            "counters": {s.value: c.as_dict() for s, c in runtime.counters.items()},
        },
        "diary_last": runtime.diary[-3:],
        "flow": {
            "verdict": runtime._flow_verdict,
            "zero_flow_seconds": round(runtime._zero_flow.seconds),
        },
        # Run time per outdoor class (health check 4.15).
        "duty": {
            key: duty_attributes(runtime.duty, key)
            for key in ("continuous_below", "short_runs_from")
        },
        # Carnot efficiency factor per period (health check 4.14).
        "efficiency_factors": {
            k: f.as_attributes() | {"value": f.value}
            for k, f in runtime.efficiency_factors.items()
        },
        "charges_kept": len(runtime.charges),
        "states": states,
        "since": runtime.since.isoformat() if runtime.since else None,
        # Own sensors whose past is in their statistics (or that need none),
        # and imported sums still to shift.
        "history_done": sorted(runtime.history_done),
        "history_shift": sorted(runtime.history_shift),
        # Hours added once (0.4.6) between the rows of older imports.
        "history_dense": runtime.history_dense,
        "history_gaps_filled": runtime.history_gaps_filled,
        "events": runtime.events,
        "jumps": runtime.jumps,
        "tracker": runtime.tracker.as_dict(),
        "findings": {
            k: f.as_attributes() | {"problem": f.problem}
            for k, f in runtime.findings.items()
        },
        "diary_days": len(runtime.diary),
        "runs_kept": len(runtime.runs),
        "defrosts_kept": len(runtime.defrosts),
        "observation_gaps": [
            [lo.isoformat(), hi.isoformat()] for lo, hi in runtime.gaps
        ],
        "starts_per_year": runtime.starts_per_year(now).as_attributes(),
        # Price sensor: hours read so far, priced days, hours from its states.
        "prices": None
        if runtime.prices is None
        else {
            "until": _iso(runtime.prices.until),
            "refreshed_at": _iso(runtime.prices.refreshed_at),
            "days": None if runtime.prices.days is None else len(runtime.prices.days),
            "hours_from_states": runtime.prices.hours_from_states,
            "current": runtime.prices.current(),
            # Grid and own electricity (allocation.py): rule, battery coupling.
            "allocation": runtime.prices.rule,
            "same_inverter": runtime.prices.same_inverter,
        },
        "today": runtime.cycles("today", now).__dict__,
        "totals": runtime.totals.as_dict(),
        "month": month.as_dict() if month else None,
        "source": _source_entities(hass, set(runtime.entities.values()), mask),
        "period_starts": {
            p.value: s.isoformat() if s else None
            for p, s in runtime.marks.starts.items()
        },
    }


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None
