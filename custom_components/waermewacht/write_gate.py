"""When an entity's state is written to Home Assistant.

The recorder stores a row for every state change event, and Home Assistant
fires one whenever the state or any attribute differs from the last written
one, also when the attribute is in `_unrecorded_attributes` (that only leaves
it out of the stored row). Attributes that follow a counter (energy, costs,
own share) change every minute while the heat pump runs: written each time,
a ratio sensor whose value stays the same for hours wrote ~1,100 rows a day
(measured 2026-12-03 in the owner's installation).

So: a write is due at once when the entity shows something new (state,
availability, any other attribute, or a counter attribute that comes or
goes); when only the values of such counter attributes changed, at most
every `interval` seconds; when nothing changed, not at all (Home Assistant
would find it unchanged anyway).

Copies: tarifwacht/custom_components/tarifwacht/write_gate.py (derived).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

# Attributes that move with the counters; a change of only these waits.
COUNTER_ATTRIBUTES = frozenset(
    {
        "heat_kwh",
        "electricity_kwh",
        "standby_kwh",
        "kwh_from_grid",
        "kwh_own",
        "grid_share",
        "own_share_by_mode",
        "kwh_own_by_mode",
        "kwh_from_grid_by_mode",
        "average_price_eur_per_kwh",
        "hours_fixed_price",
        "hours_without_price",
        "hours_all_grid",
        "heat_pump_cost_eur",
        "electricity_base_cost_eur",
        "gas_kwh",
        "gas_cost_eur",
        "gas_base_cost_eur",
    }
)

# A quarter of an hour: the card and the attributes lag at most that much.
ATTRIBUTE_INTERVAL_SECONDS = 15 * 60


class Shown(NamedTuple):
    """What an entity would write: `urgent` makes a write due at once (state,
    availability, ..., the attributes other than the counter ones and which
    counter attributes there are), `full` is all of it."""

    urgent: tuple[Any, ...]
    full: tuple[Any, ...]


def shown(
    state: tuple[Any, ...],
    attributes: Mapping[str, Any] | None,
    counters: frozenset[str] = COUNTER_ATTRIBUTES,
) -> Shown:
    """`state`: state, availability and what else Home Assistant writes."""
    attributes = dict(attributes or {})
    rest = {k: v for k, v in attributes.items() if k not in counters}
    present = frozenset(k for k in attributes if k in counters)
    return Shown((*state, rest, present), (*state, attributes))


class WriteGate:
    """Decides per entity whether a write is due."""

    def __init__(self, interval_seconds: float = ATTRIBUTE_INTERVAL_SECONDS) -> None:
        self._interval = interval_seconds
        self._written: Shown | None = None
        self._at = 0.0

    def due(self, now_shown: Shown, now: float) -> bool:
        """True (and noted as written) when something new is shown, or only
        counter attributes changed and the interval has passed."""
        last = self._written
        if last is not None and (
            now_shown.full == last.full
            or (now_shown.urgent == last.urgent and now - self._at < self._interval)
        ):
            return False
        self._written, self._at = now_shown, now
        return True
