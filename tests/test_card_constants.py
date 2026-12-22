"""The cards repeat a few figures of the Python side; they must match.

The boiler card says what the energy signature still lacks ("2 of 8 weeks")
and names the sensors it reads by translation key.
"""

import json
import re
from pathlib import Path

from custom_components.waermewacht import cycling, heat_load
from custom_components.waermewacht.gas_sensor import GAS_DESCRIPTIONS, OIL_NAMES

CARD = (
    Path(__file__).parent.parent
    / "custom_components"
    / "waermewacht"
    / "frontend"
    / "waermewacht-card.js"
).read_text(encoding="utf-8")


def test_signature_needs_match_heat_load() -> None:
    match = re.search(
        r"SIGNATURE_NEEDS = \{ weeks: ([\d.]+), spread: ([\d.]+), frost_days: ([\d.]+) \}",
        CARD,
    )
    assert match, "SIGNATURE_NEEDS not found in the card"
    weeks, spread, frost = (float(v) for v in match.groups())
    assert weeks == heat_load.MIN_WEEKS
    assert spread == heat_load.MIN_SPREAD
    assert frost == heat_load.MIN_FROST_DAYS


def test_boiler_card_knows_every_gas_sensor() -> None:
    keys = {d.key for d in GAS_DESCRIPTIONS} | set(OIL_NAMES.values())
    for key in keys:
        assert f"{key}:" in CARD, f"no tile text for {key}"


def test_card_knows_the_heat_load_seasons() -> None:
    """The analysis card names the season of the heat load (attribute
    season of "Heizlast je Kelvin")."""
    assert f'season === "{heat_load.CURRENT_SEASON}"' in CARD
    assert f"{{ {heat_load.CURRENT_SEASON}: t.current, " in CARD
    assert f"{heat_load.PREVIOUS_SEASON}: t.previousSeason }}[a.season]" in CARD


def test_card_knows_the_starts_projection() -> None:
    """The cycling card shows the sensor "starts per year" with a text for
    every method (in both languages) and every field class."""
    assert f"const PROJECTION_DAYS = {cycling.PROJECTION_DAYS};" in CARD
    assert f'a.method === "{cycling.METHOD_12_MONTHS}"' in CARD
    assert f'a.method === "{cycling.METHOD_HEATING_DAYS}"' in CARD
    for text in ("projected:", "projectedHeatingDays:", "lastTwelveMonths:"):
        assert CARD.count(text) == 2, text
    texts = re.findall(r"fieldClasses: \{([^}]*)\}", CARD)
    assert len(texts) == 2, "one per language"
    for found in texts:
        for key in cycling.FIELD_CLASSES:
            assert f"{key}:" in found, key
    assert f'{cycling.TOO_FEW_HOURS}: "' in CARD
    assert f'"{cycling.TOO_FEW_DAYS}"' in CARD


def test_month_chart_reads_season_sensors_that_exist() -> None:
    """The month chart finds the season start in the attribute period_start
    of these sensors; each must be a sensor of the integration."""
    match = re.search(r"const SEASON_KEYS = \[([^\]]*)\];", CARD)
    assert match, "SEASON_KEYS not found in the card"
    keys = re.findall(r'"([a-z_]+)"', match.group(1))
    strings = json.loads(
        (
            Path(__file__).parent.parent
            / "custom_components"
            / "waermewacht"
            / "strings.json"
        ).read_text(encoding="utf-8")
    )
    assert keys
    for key in keys:
        assert key in strings["entity"]["sensor"], key


def _hints(lang: str) -> dict[str, str]:
    """The tooltips of one language (TEXT.<lang>.hints)."""
    start = CARD.index(f"\n  {lang}: {{")
    block = CARD[CARD.index("    hints: {\n", start) :]
    block = block[: block.index("\n    },\n")]
    return dict(re.findall(r'^      ([a-z_0-9]+): "(.*)",$', block, re.M))


def test_every_tile_has_a_tooltip_in_both_languages() -> None:
    """Each tile (and each row and column of the ratio table) explains
    itself on hover, in German and English alike."""
    de, en = _hints("de"), _hints("en")
    assert de.keys() == en.keys()
    used = set(re.findall(r'_own\("([a-z_0-9]+)"', CARD))
    used |= set(re.findall(r'_boilerTile\(t, "([a-z_0-9]+)"', CARD))
    used |= set(re.findall(r'_duty\(t, "([a-z_0-9]+)"', CARD))
    used |= set(re.findall(r"t\.hints\.([a-z_0-9]+)", CARD))
    # Built from a variable (gas or oil, the ratio table).
    used |= {"gas_consumption_year", "oil_consumption_year"}
    used |= {"gas_cost_year", "oil_cost_year", "cost_month", "cost_season"}
    used |= {"cost_today", "cost_yesterday"}
    used |= {"gas_savings_season", "heat_pump_share_month", "heat_pump_share_season"}
    used |= {f"scope_{s}" for s in ("heating", "dhw", "combined", "cooling")}
    used |= {f"period_{p}" for p in ("today", "month", "season", "total")}
    assert used <= de.keys(), used - de.keys()
    assert all(de.values()) and all(en.values())


def test_boiler_card_knows_the_burner_figures() -> None:
    """The boiler card lists the burner sensors and the fields of their
    table per outdoor band (burner.ratios_as_dict), with a tile text each."""
    from custom_components.waermewacht.burner import Ratios, ratios_as_dict
    from custom_components.waermewacht.gas_sensor import BURNER_DESCRIPTIONS

    keys = [d.key for d in BURNER_DESCRIPTIONS]
    assert f"const BURNER_KEYS = {json.dumps(keys)};" in CARD
    for key in keys:
        assert CARD.count(f"{key}:") == 4, f"tile and hint texts for {key}"
    fields = set(ratios_as_dict(Ratios(0, None, None, None, None))) - {"days"}
    columns = re.search(r"const BURNER_COLUMNS = \[(.*)\];", CARD)
    assert columns, "BURNER_COLUMNS not found in the card"
    assert set(re.findall(r'\["(\w+)", \d\]', columns.group(1))) == fields
    for field in fields:
        heads = re.findall(rf"[{{ ]{field}: \"", CARD)
        assert len(heads) == 2, f"table head for {field}"


def test_measured_curve_knows_every_verdict() -> None:
    """The measured heating curve colours the days by the verdict of their
    band (rooms.py), with a legend text each and one for "no verdict yet"."""
    from custom_components.waermewacht import rooms

    texts = re.findall(r"curveBands: \{([^}]*)\}", CARD)
    assert len(texts) == 2, "one per language"
    for found in texts:
        for verdict in (rooms.LOWER_POSSIBLE, rooms.FITS, rooms.TOO_LOW):
            assert f"{verdict}:" in found, verdict
    assert CARD.count("curveNoVerdict:") == 2
    for _low, _high, label in rooms.BANDS:
        assert re.search(rf'["{{ ]{label}"?: \[', CARD), label
