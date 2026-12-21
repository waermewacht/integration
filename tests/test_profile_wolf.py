"""Wolf CHA via Wolf SmartSet (core `wolflink`): template against its fixture."""

from __future__ import annotations

import pytest

from custom_components.waermewacht.counter import UNIT_FACTORS
from custom_components.waermewacht.model import ENERGY_SIGNALS, Activity, Signal
from custom_components.waermewacht.profiles import (
    RegistryEntry,
    find,
    parse_compressor,
)
from custom_components.waermewacht.profiles_wolf import WOLF

from .conftest import load_fixture

FIXTURE = "wolflink_cha07.json"
SYSTEM = "123456"
S = "sensor.warmepumpe_"


def rows() -> list[dict]:
    return load_fixture(FIXTURE)["entities"]


def entries(platform: str = "wolflink") -> list[RegistryEntry]:
    return [
        RegistryEntry(e["entity_id"], platform, e["unique_id"], e["original_name"])
        for e in rows()
    ]


def states() -> dict[str, dict]:
    return {e["entity_id"]: e for e in rows()}


EXPECTED = {
    Signal.HEAT_HEATING: f"{S}energiemenge_hz",
    Signal.HEAT_DHW: f"{S}energiemenge_ww",
    Signal.HEAT_COOLING: f"{S}energiemenge_kuhl",
    Signal.COMPRESSOR: f"{S}verdichterfrequenz",
    Signal.ACTIVITY: f"{S}betriebsart_heizgerat",
    Signal.OUTDOOR_TEMP: f"{S}aussentemperatur",
    Signal.FLOW_TEMP: f"{S}kesseltemperatur",  # not Sammler, not the mixer's
    Signal.RETURN_TEMP: f"{S}rucklauftemperatur",
    Signal.FLOW_RATE: f"{S}heizkreisdurchfluss",
    Signal.DHW_TEMP: f"{S}warmwassertemperatur",
    Signal.SYSTEM_PRESSURE: f"{S}anlagendruck",
}


def test_template_finds_every_signal() -> None:
    (match,) = find(WOLF, entries())
    assert match.prefix == SYSTEM
    assert match.entities == EXPECTED
    # Not in the normal portal view of the CHA-07 (see profiles_wolf.py).
    assert match.missing == [Signal.STARTS_TOTAL]
    assert WOLF.experimental
    assert WOLF.required == (Signal.COMPRESSOR, Signal.HEAT_HEATING)


def test_no_electricity_counter() -> None:
    """Wolf has electricity as power and day/month/year sums only: the user
    adds a meter of their own; neither the power nor the sums are taken."""
    elec = {s for s in ENERGY_SIGNALS if s.value.startswith(("elec_", "aux_"))}
    assert not elec & set(WOLF.signals)
    (match,) = find(WOLF, entries())
    taken = set(match.entities.values())
    assert f"{S}leistungsaufnahme_wp_ehz" not in taken
    assert not {e for e in taken if "verbrauch" in e}


def test_energy_entities_are_counters_in_kwh() -> None:
    (match,) = find(WOLF, entries())
    known = states()
    for signal in (Signal.HEAT_HEATING, Signal.HEAT_DHW, Signal.HEAT_COOLING):
        attributes = known[match.entities[signal]]["attributes"]
        assert attributes["unit_of_measurement"] in UNIT_FACTORS
        assert attributes["state_class"] == "total_increasing"


def test_required_signals() -> None:
    for ptid in ("270048", "270059"):
        rest = [e for e in entries() if not e.unique_id.startswith(f"{SYSTEM}:{ptid}")]
        assert find(WOLF, rest) == [], ptid


def test_compressor_on_off_as_fallback() -> None:
    """Without the frequency the list sensor "Verdichter" (Aus/Ein) serves."""
    rest = [e for e in entries() if "270048" not in e.unique_id]
    rest.append(
        RegistryEntry(
            f"{S}verdichter", "wolflink", f"{SYSTEM}:27001700001", "Verdichter"
        )
    )
    (match,) = find(WOLF, rest)
    assert match.entities[Signal.COMPRESSOR] == f"{S}verdichter"


@pytest.mark.parametrize(
    ("state", "running"),
    [
        ("42", True),
        ("0", False),
        ("ein", True),
        ("aus", False),
        ("Ein", True),
        ("on", True),
        ("off", False),
        ("unknown", None),
        (None, None),
    ],
)
def test_compressor_states(state: str | None, running: bool | None) -> None:
    """Frequency in Hz, or the wolflink state keys of "Aus"/"Ein"."""
    assert parse_compressor(state) is running


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        # wolflink's translation keys (const.STATES) ...
        ("heizbetrieb", Activity.HEATING),
        ("warmwasser", Activity.DHW),
        ("antilegionellenfunktion", Activity.DHW),
        ("standby", Activity.OFF),
        # ... and the texts it keeps as they are.
        ("Abtaubetrieb", Activity.DEFROST),
        ("Aktive Kühlung", Activity.COOLING),
        ("HZ-Nachlauf", Activity.OFF),
        ("WW-Nachlauf", Activity.OFF),
        ("Nachlauf K", Activity.OFF),
        ("Frostschutz HK", Activity.OTHER),
        ("Durchfluss gering", Activity.OTHER),
        ("Vorwärmung", Activity.OTHER),
        ("Pool", Activity.OTHER),
        ("7", Activity.OTHER),  # a value outside the list
        ("unknown", None),
    ],
)
def test_activity(state: str, expected: Activity | None) -> None:
    assert WOLF.parse_activity(state) is expected


def test_every_listed_activity_text_is_known_or_other() -> None:
    """All list texts of the fixture map to something, none crash."""
    for text in load_fixture(FIXTURE)["activity_options"]:
        assert WOLF.parse_activity(text) in Activity


@pytest.mark.parametrize(
    ("unique_id", "expected"),
    [
        (f"{SYSTEM}:27005900001", (SYSTEM, "270059")),
        (f"{SYSTEM}:4002700001", (SYSTEM, "40027")),  # five-digit PTID
        (f"{SYSTEM}:270059", None),
        ("abc:27005900001", None),
    ],
)
def test_unique_id_format(unique_id: str, expected: tuple[str, str] | None) -> None:
    assert WOLF.split(unique_id) == expected


def test_other_platform_ignored() -> None:
    assert find(WOLF, entries(platform="ism7mqtt")) == []
