"""Summary at the top of the settings form: what the entry reads and what is
missing with its consequence."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.waermewacht.summary import (
    T,
    _num,
    boiler_summary,
    heat_pump_summary,
)

COMPONENT = Path(__file__).parent.parent / "custom_components" / "waermewacht"

EMS_ESP = {
    "heat_heating": "sensor.boiler_nrgheat",
    "elec_heating": "sensor.boiler_meterheat",
    "heat_dhw": "sensor.boiler_dhw_nrg",
    "elec_dhw": "sensor.boiler_dhw_meter",
    "heat_cooling": "sensor.boiler_nrgcool",
    "elec_cooling": "sensor.boiler_metercool",
    "aux_heating": "sensor.boiler_metereheatheat",
    "compressor": "binary_sensor.boiler_hpcompon",
    "activity": "sensor.boiler_hpactivity",
    "starts_total": "sensor.boiler_totalcompstarts",
    "outdoor_temp": "sensor.boiler_outdoortemp",
    "flow_temp": "sensor.boiler_hptc1",
    "return_temp": "sensor.boiler_hptc0",
}


def test_template_entry_with_everything() -> None:
    text = heat_pump_summary(
        EMS_ESP,
        {
            "electricity_price": 27.75,
            "design_outdoor_temp": -12.0,
            "starts_per_hour": 4,
            "short_run_minutes": 12,
        },
        "EMS-ESP",
        "de",
    )
    assert text == (
        "**Eingerichtet**\n"
        "- **Quelle:** Vorlage EMS-ESP\n"
        "- **Zähler:** Heizen: Wärme, Strom · Warmwasser: Wärme, Strom"
        " · Kühlen: Wärme, Strom · Heizstab je Betriebsart\n"
        "- **Betrieb:** Kompressor ✓, Betriebsart ✓, Startzähler ✓\n"
        "- **Messwerte:** außen ✓, Vorlauf ✓, Rücklauf ✓\n"
        "- **Strompreis:** fest 27,75 ct/kWh\n"
        "- **PV-Aufteilung:** aus\n"
        "- **Grenzen:** 4 Starts/h, Kurzlauf 12 min, kritisch 6 min"
    )


@pytest.mark.parametrize(
    ("month", "language", "shown"),
    [
        ("7", "de", None),
        (None, "de", None),
        ("10", "de", "Saison ab Oktober"),
        ("3", "en", "season from March"),
    ],
)
def test_season_start_only_when_moved(
    month: str | None, language: str, shown: str | None
) -> None:
    """The season start shows under the limits only when it is not July."""
    options = {"electricity_price": 27.75}
    if month is not None:
        options["season_start_month"] = month
    text = heat_pump_summary(EMS_ESP, options, "EMS-ESP", language)
    limits = next(
        line for line in text.splitlines() if "Starts/h" in line or "starts/h" in line
    )
    if shown is None:
        assert "Saison" not in limits
        assert "season" not in limits
    else:
        assert limits.endswith(f", {shown}")


def test_own_mapping_without_feed_in_meter() -> None:
    """Own mapping, one meter for all, grid import without feed-in and PV:
    the hints say what that costs."""
    text = heat_pump_summary(
        {
            "heat_total": "sensor.wmz",
            "elec_heating": "sensor.elec_heating",
            "elec_dhw": "sensor.elec_dhw",
            "compressor": "binary_sensor.compressor",
            "activity": "sensor.status",
            "outdoor_temp": "sensor.outdoor",
        },
        {
            "electricity_price_entity": "sensor.tibber",
            "electricity_price": 30,
            "grid_import_entity": "sensor.grid",
            "battery_charged_entity": "sensor.charged",
            "starts_per_day": 30,
        },
        None,
        "de",
    )
    lines = text.split("\n")[1:]
    assert lines[0] == "- **Quelle:** eigene Zuordnung"
    assert lines[1] == (
        "- **Zähler:** Heizen: Wärme gesamt, Strom · Warmwasser: Wärme gesamt, Strom"
    )
    assert "- **Strompreis:** Sensor (sonst 30 ct/kWh)" in lines
    assert "- **PV-Aufteilung:** Wärmepumpe zuerst, mit Batterie" in lines
    assert "30 Starts/Tag" in text
    assert text.endswith(
        "**Was fehlt**\n"
        "- Keine Normaußentemperatur: Heizlast nur je Kelvin.\n"
        "- Kein Einspeise- und PV-Zähler: die PV-Aufteilung rechnet nur"
        " „Wärmepumpe zuerst aus dem Netz“."
    )


def test_missing_meters_and_activity_in_english() -> None:
    text = heat_pump_summary(
        {"heat_heating": "sensor.heat", "elec_heating": "sensor.e", "elec_dhw": "x"},
        {},
        None,
        "en-GB",
    )
    assert (
        "- **Meters:** Heating: heat, electricity · Hot water: no heat, electricity"
        in text
    )
    hints = text.split("**Missing**\n")[1].split("\n")
    assert hints == [
        "- No hot water heat meter: no performance factor for hot water and "
        "heating+DHW.",
        "- No compressor state: no runs and starts, standby only from the heat.",
        "- No activity: no defrosts, no spread, no mean flow temperature.",
        "- No outdoor temperature: no performance curve, heat load or degree days.",
        "- No electricity price: no costs and no comparison with the old boiler.",
    ]


def test_heat_total_without_activity() -> None:
    text = heat_pump_summary(
        {"heat_total": "a", "elec_total": "b", "compressor": "c"}, {}, None, "de"
    )
    assert "- **Zähler:** Heizen: Wärme gesamt, Strom gesamt" in text
    assert (
        "- Erzeugte Wärme gesamt ohne Betriebsart: alle Wärme zählt zum Heizen." in text
    )


def test_gas_entry() -> None:
    text = boiler_summary(
        {},
        {"gas_total": "sensor.gas", "outdoor_temp": "sensor.out", "flow_temp": "f"},
        {"gas_price": 11.5},
        oil=False,
        language="de",
    )
    assert text == (
        "**Eingerichtet**\n"
        "- **Art:** Gasheizung\n"
        "- **Zähler:** gesamt (Heizen und Warmwasser)\n"
        "- **Messwerte:** außen ✓, Vorlauf ✓\n"
        "- **Brenner:** Starts –, Laufzeit –\n"
        "- **Gaspreis:** 11,5 ct/kWh · Nutzungsgrad 0,87 · Normaußentemperatur –\n"
        "\n"
        "**Was fehlt**\n"
        "- Gesamtzähler ohne Warmwasserzähler und ohne Haken"
        " „Vorlauffühler sitzt im Heizkreis“: kein Vorlauf bei 0 °C.\n"
        "- Keine Normaußentemperatur: Heizlast nur je Kelvin."
    )
    # With the flow sensor in the heating circuit nothing is missing there.
    circuit = boiler_summary(
        {"flow_in_circuit": True},
        {"gas_total": "sensor.gas", "outdoor_temp": "sensor.out", "flow_temp": "f"},
        {"gas_price": 11.5, "design_outdoor_temp": -12.0},
        oil=False,
        language="de",
    )
    assert "Vorlauf ✓ (im Heizkreis)" in circuit
    assert "Was fehlt" not in circuit
    # Burner counters (burner.py) show in their own line.
    burner = boiler_summary(
        {},
        {
            "gas_total": "g",
            "outdoor_temp": "o",
            "burner_starts": "s",
            "burner_hours": "h",
        },
        {},
        oil=False,
        language="de",
    )
    assert "- **Brenner:** Starts ✓, Laufzeit ✓\n" in burner


def test_oil_tank_by_hand() -> None:
    text = boiler_summary(
        {"fuel": "oil", "manual_unit": "tank"},
        {"outdoor_temp": "sensor.out"},
        {"boiler_type": "condensing", "oil_price": 98.5, "design_outdoor_temp": -10},
        oil=True,
        language="en",
    )
    assert "- **Kind:** Oil boiler" in text
    assert "- **Meters:** tank level" in text
    assert "- **Oil price:** 98.5 €/100 l" in text
    assert "design temperature -10 °C" in text
    assert "Missing" not in text


def test_oil_from_burner_run_time() -> None:
    text = boiler_summary(
        {"fuel": "oil"},
        {"outdoor_temp": "sensor.out", "burner_hours": "sensor.burner"},
        {"boiler_type": "condensing", "oil_per_burner_hour": 2.3},
        oil=True,
        language="de",
    )
    assert "- **Zähler:** Brennerlaufzeit × 2,3 l/h\n" in text
    assert "Laufzeit ✓" in text


def test_whole_kwh_heat_meter_without_compressor() -> None:
    """Without a compressor a heat meter in whole kWh costs running
    electricity (standby until its first step); with one nothing is said."""
    meters = {"heat_total": "sensor.wmz", "elec_total": "sensor.elec"}
    hint = (
        "- Ohne Kompressor zählt bei einem Wärmezähler in ganzen kWh ein Teil des"
        " Laufstroms als Stillstand – Kompressor eintragen, wenn vorhanden."
    )
    text = heat_pump_summary(meters, {}, None, "de", coarse_heat=True)
    hints = text.split("**Was fehlt**\n")[1].split("\n")
    assert (
        hints[
            hints.index(
                "- Kein Kompressor-Zustand: keine Läufe und Starts, Stillstand nur über die Wärme."
            )
            + 1
        ]
        == hint
    )
    assert hint not in heat_pump_summary(meters, {}, None, "de")
    with_compressor = {**meters, "compressor": "binary_sensor.c"}
    assert "ganzen kWh" not in heat_pump_summary(
        with_compressor, {}, None, "de", coarse_heat=True
    )
    english = heat_pump_summary(meters, {}, None, "en", coarse_heat=True)
    assert (
        "- Without a compressor, part of the running electricity counts as standby"
        " with a heat meter in whole kWh – map the compressor if there is one."
        in english
    )


def test_temperatures_without_statistics() -> None:
    """Modbus sensors without a state class (forum, PN 09.11.): no
    performance curve and heat load, no flow temperature at 0 °C."""
    from custom_components.waermewacht.model import Signal

    text = heat_pump_summary(
        EMS_ESP,
        {"electricity_price": 30.0, "design_outdoor_temp": -12.0},
        None,
        "de",
        no_statistics={Signal.OUTDOOR_TEMP, Signal.FLOW_TEMP},
    )
    assert "- Außentemperatur ohne Langzeitstatistik (keine state_class)" in text
    assert "- Vorlauf ohne Langzeitstatistik (keine state_class)" in text
    # Without the flow's statistics the return does not matter any more.
    assert "Rücklauf ohne" not in text
    # Only the return (forum 95035 #117): named, with its own consequence.
    only_return = heat_pump_summary(
        EMS_ESP,
        {"electricity_price": 30.0, "design_outdoor_temp": -12.0},
        None,
        "de",
        no_statistics={Signal.RETURN_TEMP},
    )
    assert (
        "- Rücklauf ohne Langzeitstatistik (keine state_class): Gütegrad vor "
        "der Einrichtung nur mit dem Vorlauf (eher zu hoch)."
    ) in only_return
    assert "kein Vorlauf bei 0 °C" not in only_return
    complete = heat_pump_summary(
        EMS_ESP, {"electricity_price": 30.0, "design_outdoor_temp": -12.0}, None, "de"
    )
    assert "Langzeitstatistik" not in complete


@pytest.mark.parametrize(
    ("value", "digits", "expected"),
    [(90, 0, "90"), (100, 0, "100"), (0, 0, "0"), (0.5, 2, "0,5"), (90.0, 2, "90")],
)
def test_number_keeps_whole_numbers(value: float, digits: int, expected: str) -> None:
    assert _num(value, 1, digits) == expected


def test_system_pressure_named_only_when_mapped() -> None:
    """Rare field: named in the overview only when mapped; without
    statistics the hint says the pressure check is missing."""
    from custom_components.waermewacht.model import Signal

    with_pressure = {**EMS_ESP, "system_pressure": "sensor.boiler_syspress"}
    options = {"electricity_price": 27.75, "design_outdoor_temp": -12.0}
    text = heat_pump_summary(with_pressure, options, "EMS-ESP", "de")
    assert "- **Messwerte:** außen ✓, Vorlauf ✓, Rücklauf ✓, Anlagendruck ✓\n" in text
    assert "Anlagendruck" not in heat_pump_summary(EMS_ESP, options, "EMS-ESP", "de")
    text = heat_pump_summary(
        with_pressure,
        options,
        "EMS-ESP",
        "de",
        no_statistics={Signal.SYSTEM_PRESSURE},
    )
    assert "Anlagendruck ohne Langzeitstatistik" in text


def test_source_temperature_named_only_when_mapped() -> None:
    """Brine/water only: named in the overview when mapped; without
    statistics the hint says what is missing."""
    from custom_components.waermewacht.model import Signal

    brine = {**EMS_ESP, "source_temp": "sensor.vitocal_primary_supply_temperature"}
    options = {"electricity_price": 27.75, "design_outdoor_temp": -12.0}
    text = heat_pump_summary(brine, options, None, "de")
    assert "- **Messwerte:** außen ✓, Vorlauf ✓, Rücklauf ✓, Quelle (Sole) ✓\n" in text
    assert "Sole" not in heat_pump_summary(EMS_ESP, options, "EMS-ESP", "de")
    english = heat_pump_summary(brine, options, None, "en")
    assert "source (brine) ✓" in english
    text = heat_pump_summary(
        brine, options, None, "de", no_statistics={Signal.SOURCE_TEMP}
    )
    assert "Quelltemperatur ohne Langzeitstatistik" in text


@pytest.mark.parametrize(
    ("language", "shown"),
    [
        ("de", "**Auswertung ab:** 01.10.2026"),
        ("en", "**Evaluation from:** 2026-10-01"),
    ],
)
def test_analysis_from_is_shown(language: str, shown: str) -> None:
    """A fresh start of the evaluation is easy to forget: shown on top."""
    options = {"electricity_price": 27.75, "analysis_from": "2026-10-01"}
    assert shown in heat_pump_summary(EMS_ESP, options, "EMS-ESP", language)
    without = heat_pump_summary(
        EMS_ESP, {"electricity_price": 27.75}, "EMS-ESP", language
    )
    assert "2026" not in without


@pytest.mark.parametrize(
    ("language", "shown"),
    [
        ("de", "Heizstab je Betriebsart (Wärme dazugezählt)"),
        ("en", "backup heater per mode (its heat added)"),
    ],
)
def test_heater_heat_added(language: str, shown: str) -> None:
    """Heat meter without the heater (issue #25): the summary says so."""
    text = heat_pump_summary(EMS_ESP, {"add_aux_heat": True}, "EMS-ESP", language)
    assert shown in text
    plain = heat_pump_summary(EMS_ESP, {}, "EMS-ESP", language)
    assert shown not in plain
    by_template = heat_pump_summary(
        EMS_ESP, {}, "Vaillant myVAILLANT", language, aux_heat_added=True
    )
    assert shown in by_template


@pytest.mark.parametrize(
    ("language", "off", "on"),
    [
        (
            "de",
            "- **Heizstab:** Strom zählt mit, Wärme nicht. Misst dein Wärmezähler "
            "den Heizstab nicht mit, setz unten unter „Grenzen und Auswertung“ das "
            "Häkchen „Wärme des Heizstabs dazuzählen“.\n",
            "- **Heizstab:** Strom und Wärme zählen mit.\n",
        ),
        (
            "en",
            "- **Backup heater:** its electricity counts, its heat does not. If your "
            "heat meter does not measure the backup heater, tick “Add the backup "
            "heater's heat” below under “Limits and evaluation”.\n",
            "- **Backup heater:** electricity and heat count.\n",
        ),
    ],
)
def test_heater_line_with_a_heat_meter_of_ones_own(
    language: str, off: str, on: str
) -> None:
    """Issue #25: the check box is easy to miss, so the summary names it. Not
    under "Missing": a meter that sees the heater needs no tick."""
    text = heat_pump_summary(EMS_ESP, {}, None, language, own_heat_meter=True)
    assert off in text
    assert on not in text
    configured = text.split("\n\n", maxsplit=1)[0] + "\n"
    assert off in configured
    ticked = heat_pump_summary(
        EMS_ESP, {"add_aux_heat": True}, None, language, own_heat_meter=True
    )
    assert on in ticked
    assert off not in ticked
    # Without a heater meter there is nothing to say.
    plain = {k: v for k, v in EMS_ESP.items() if k != "aux_heating"}
    without = heat_pump_summary(plain, {}, None, language, own_heat_meter=True)
    assert on not in without
    assert off not in without


@pytest.mark.parametrize(("index", "path"), [(1, "de"), (0, "en")])
def test_heater_line_names_the_real_labels(index: int, path: str) -> None:
    """The names of the section and the check box as the form shows them."""
    texts = json.loads(
        (COMPONENT / "translations" / f"{path}.json").read_text(encoding="utf-8")
    )
    limits = texts["options"]["step"]["init"]["sections"]["limits"]
    line = T["aux_own_not_added"][index]
    assert limits["name"] in line
    assert limits["data"]["add_aux_heat"] in line
