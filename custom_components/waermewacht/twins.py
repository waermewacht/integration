"""A second entry for a heat pump that already has one. Pure Python.

Wanted, for example, to compare the maker's figures with meters of one's own
(waermewacht#25). An entry found by a template is identified by its source
("template:prefix"), an own mapping by its main meter; a further entry with the
same id gets a number behind it ("mypyllant:home#2"), since Home Assistant
replaces an entry when a new one carries its unique id.
"""

from __future__ import annotations

import re
from collections.abc import Container, Mapping

from .model import ELEC_SIGNALS, HEAT_SIGNALS, Signal

_NUMBER = re.compile(r"#\d+$")


def main_meter(entities: Mapping[str, str | None]) -> str | None:
    """The first meter of a mapping, else the compressor."""
    for signal in (
        *HEAT_SIGNALS.values(),
        Signal.HEAT_TOTAL,
        *ELEC_SIGNALS.values(),
        Signal.ELEC_TOTAL,
        Signal.COMPRESSOR,
    ):
        if entity_id := entities.get(signal.value):
            return entity_id
    return None


def base_unique_id(unique_id: str | None) -> str | None:
    """The unique id without the number of a further entry."""
    return unique_id and _NUMBER.sub("", unique_id)


def free_unique_id(unique_id: str, taken: Container[str | None]) -> str:
    """The unique id, numbered when another entry carries it."""
    if unique_id not in taken:
        return unique_id
    number = 2
    while f"{unique_id}#{number}" in taken:
        number += 1
    return f"{unique_id}#{number}"
