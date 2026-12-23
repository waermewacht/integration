"""Source templates: which entity of an integration is which signal.

Pure Python, no Home Assistant imports: the caller passes registry entries as
`RegistryEntry` tuples. Templates are data; the core knows no vendor.
Sources of every name and value: docs/ENTWICKLUNG.md, section 4.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import tzinfo
from functools import cached_property
from typing import NamedTuple

from .model import ACTIVITY_PARTS, Activity, Signal

# Signals whose "unavailable" means no measurement, not a source that is
# down: EMS-ESP 3.9 marks the flow of Bosch/Buderus heat pumps unavailable
# below their measuring range (about 900 l/h; 3.8 showed -1). No repair
# issue, and the setup still finds them (otherwise it left the flow empty,
# and users took the heating circuit's PC1; simon42 95035 #391, #400). The
# local activity only stands in for the cloud one (ACTIVITY_LOCAL).
NO_VALUE_UNAVAILABLE = frozenset({Signal.FLOW_RATE, Signal.ACTIVITY_LOCAL})

# "<gateway>-<key>" (Bosch HomeCom, HeishaMon "<entry id>-<TOPxx>"): split
# at the first "-", keys may contain one ("dhw1-delta_t").
DASH_ID = r"(?P<prefix>[^-]+)-(?P<key>.+)"


class RegistryEntry(NamedTuple):
    """The parts of an entity registry entry a template matches on."""

    entity_id: str
    platform: str
    unique_id: str
    # Name the integration gave the entity (registry original_name; not the
    # user's name). Only templates whose unique ids carry no meaning use it.
    original_name: str | None = None
    # Enabled and reporting a state. Unusable entries only help to classify
    # devices (a disabled sensor still tells what its device is).
    usable: bool = True
    # Enabled, but its state is "unavailable" right now (then not usable):
    # still found for the signals of NO_VALUE_UNAVAILABLE.
    unavailable: bool = False


@dataclass(frozen=True)
class Template:
    """How to find the signals of one heat pump in one integration."""

    key: str
    label: str  # shown in the setup
    platform: str
    # Candidate keys per signal, preferred first: (entity domain, key).
    signals: dict[Signal, tuple[tuple[str, str], ...]]
    # Keys that must be present to call a device a heat pump of this template.
    required: tuple[Signal, ...]
    # Format of the unique ids: a regular expression for the whole id with
    # the groups "key" and, optionally, "prefix" (one heat pump each; missing
    # means ""). "{key}" stands for the template's own keys, tried longest
    # first, where the key cannot be told apart otherwise. With a group
    # "domain", only keys of that entity domain count.
    id_format: str = DASH_ID
    # None: the source itself does not know (ViCare "null").
    activity_values: dict[str, Activity | None] = field(default_factory=dict)
    # Values showing that the activity entity carries no activity on this
    # device (ViCare E3 compressor phase: ready / not_ready).
    activity_foreign: frozenset[str] = frozenset()
    # Keys naming the same counter in another id format (both may exist; the
    # older one often has the longer statistics, used for the backfill).
    aliases: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # Energy entities hold today's sum of a cloud's hourly values, delivered
    # up to two hours late: they start anew at midnight, and standby is told
    # from the heat of the same fetch instead of the compressor state.
    day_values: bool = False
    # Time zone in which the day values start anew; None: local time. A fixed
    # zone object (datetime.UTC), not a name: looking a name up reads the zone
    # file from disk, which must not happen on the event loop.
    day_timezone: tzinfo | None = None
    # The day values are the previous day's total (MELCloud): booked into
    # the previous day.
    previous_day: bool = False
    # Built from the integration's source code, not yet confirmed on a real
    # installation: shown as "(beta)" in the setup.
    experimental: bool = False
    # Energy is booked hour by hour from the long-term statistics the source
    # writes itself (statistic_id), not from state changes.
    hourly_statistics: bool = False
    # Heat of a mode is electricity plus environmental yield (a calculated
    # value): an hour is standby when heat does not exceed electricity.
    heat_includes_electricity: bool = False
    # The heat of the heat pump leaves out its backup heater, which reports
    # electricity only (myVAILLANT: the heater is a device of its own whose
    # "heat generated" equals its electricity): the heater's electricity is
    # added as heat, as with the option "add_aux_heat" (issue #25). Only
    # while every heat meter is the template's own (adds_aux_heat): a heat
    # meter of one's own may see the heater, the check box decides then.
    heat_excludes_aux: bool = False
    # Lowest system pressure in bar before the check "system pressure
    # dropped" turns on regardless of the trend: the pre-pressure of the
    # expansion vessel plus 0.3 bar (rule of thumb, GESUNDHEITSCHECK 4.16).
    # None: the trend only.
    min_system_pressure: float | None = None

    def statistic_id(self, unique_id: str) -> str | None:
        """Statistic id of the hourly energy of an entity, None if it has none."""
        return None

    def group(
        self, entries: Iterable[RegistryEntry]
    ) -> dict[str, dict[tuple[str, str], str]]:
        """{prefix: {(entity domain, key): entity_id}} of the usable entries."""
        by_prefix: dict[str, dict[tuple[str, str], str]] = {}
        for entry in entries:
            if entry.platform != self.platform or not entry.usable:
                continue
            parts = self.split(entry.unique_id)
            if parts is None:
                continue
            prefix, key = parts
            domain = entry.entity_id.split(".", 1)[0]
            by_prefix.setdefault(prefix, {})[(domain, key)] = entry.entity_id
        return by_prefix

    def split(self, unique_id: str) -> tuple[str, str] | None:
        """(prefix, key) of a unique id, None if it is not of this format."""
        for pattern, domain in self._id_patterns:
            match = pattern.fullmatch(unique_id)
            if match is None or (domain is not None and match["domain"] != domain):
                continue
            return match.groupdict().get("prefix") or "", match["key"]
        return None

    @cached_property
    def _id_patterns(self) -> tuple[tuple[re.Pattern[str], str | None], ...]:
        """`id_format` compiled, once per key where it names them."""
        if "{key}" not in self.id_format:
            return ((re.compile(self.id_format), None),)
        by_domain = "(?P<domain>" in self.id_format
        candidates = {
            (domain if by_domain else None, key)
            for keys in self.signals.values()
            for domain, key in keys
        }
        return tuple(
            (re.compile(self.id_format.replace("{key}", re.escape(key))), domain)
            for domain, key in sorted(candidates, key=lambda c: -len(c[1]))
        )

    def parse_activity(self, state: str | None) -> Activity | None:
        """Map an activity state; None while unknown, OTHER if not recognized.

        A template without words of its own (activity from flags, P1P2MQTT)
        reads a self-made activity entity with the words of a manual mapping.
        """
        if state is None or state in ("unknown", "unavailable", ""):
            return None
        key = state.strip().casefold()
        if key in self.activity_foreign:
            return None
        values = self.activity_values or SELF_MADE_ACTIVITY
        return values.get(key, Activity.OTHER)

    def is_foreign_activity(self, state: str | None) -> bool:
        return (state or "").strip().casefold() in self.activity_foreign


def parse_compressor(state: str | None) -> bool | None:
    """Compressor running: on/off, or a speed or modulation above 0.

    Also the German "ein"/"aus" of a list sensor (Wolf SmartSet "Verdichter",
    issue #20: the setup refused it as a status text)."""
    match (state or "").strip().casefold():
        case "on" | "ein":
            return True
        case "off" | "aus":
            return False
    try:
        return float(state or "") > 0
    except ValueError:
        return None  # unknown, unavailable


@dataclass(frozen=True)
class Match:
    """A heat pump found by a template."""

    template: Template
    prefix: str  # MQTT base of the "multiple instances" format, else ""
    entities: dict[Signal, str]
    # Other entities of the same counter (other id format), for the backfill.
    history: dict[Signal, list[str]] = field(default_factory=dict)

    @property
    def missing(self) -> list[Signal]:
        return [s for s in self.template.signals if s not in self.entities]


def drop_foreign_activity(match: Match, state_of: Callable[[str], str | None]) -> Match:
    """Without the activity (and its parts) when its entity shows a value
    that carries no activity on this device."""
    entity_id = match.entities.get(Signal.ACTIVITY)
    if entity_id is None or not match.template.is_foreign_activity(state_of(entity_id)):
        return match
    keep = {
        s: e
        for s, e in match.entities.items()
        if s is not Signal.ACTIVITY and s not in ACTIVITY_PARTS
    }
    return replace(match, entities=keep)


def _words(values: dict[Activity, tuple[str, ...]]) -> dict[str, Activity]:
    return {
        word.casefold(): activity
        for activity, words in values.items()
        for word in words
    }


# EMS-ESP: enum_hpactivity (src/core/locale_common.h) with the words of
# src/core/locale_translations.h, in the order en, de, nl, sv, pl, no, fr, tr,
# it, sk, cs; plus the index format ("Enum format = index"). Pool and alarm
# are OTHER. Checked against EMS-ESP dev 3.9.0-dev.20 on 2026-10-27.
EMS_ESP_ACTIVITY = _words(
    {
        Activity.OFF: ("0", "off", "aus", "uit", "av", "wyłączono", "kapalı", "vyp"),
        Activity.HEATING: (
            "1",
            "heating",
            "Heizen",
            "verwarmen",
            "Uppvärmning",
            "ogrzewanie",
            "oppvarming",
            "chauffage",
            "ısıtma",
            "riscaldamento",
            "kúrenie",
            "topení",
        ),
        Activity.COOLING: (
            "2",
            "cooling",
            "Kühlen",
            "koelen",
            "Kyler",
            "chłodzenie",
            "kjøling",
            "refroidissement",
            "soğuma",
            "raffreddamento",
            "chladenie",
            "chlazení",
        ),
        Activity.DHW: (
            "3",
            "hot water",
            "Warmwasser",
            "warm water",
            "varmvatten",
            "c.w.u.",
            "varmtvann",
            "eau chaude",
            "sıcak su",
            "acqua calda",
            "horúca voda",
            "horká voda",
        ),
        Activity.DEFROST: (
            "6",
            "defrost",
            "Abtauen",
            "ontdooien",
            "avfrostning",
            "odladzanie",
            "tine",
            "dégivrage",
            "buz çözücü",
            "scongelamento",
            "odmrazenie",
            "odmrazování",
        ),
    }
)
# A manual mapping parses with the EMS-ESP words. Self-made status entities
# often say "Heizung" instead of "Heizen" and the like; unknown, such a text
# counts as OTHER and the energy stays with the mode before (e.g. hot water).
# EMS-ESP never sends these words.
EMS_ESP_ACTIVITY |= _words(
    {
        Activity.HEATING: ("Heizung", "Heizbetrieb", "heat"),
        Activity.COOLING: ("Kühlung", "Kühlbetrieb", "cool"),
        Activity.DHW: (
            "Warmwasserbereitung",
            "Warmwasserbetrieb",
            "Trinkwasser",
            "Trinkwarmwasser",
            "Brauchwasser",
            "dhw",
            "domestic hot water",
        ),
        Activity.DEFROST: ("Abtauung", "Abtaubetrieb", "defrosting"),
        # Vaillant's Energy Manager State next to meters of one's own in a
        # manual mapping (issue #25: STANDBY, HEATING, DHW, COOLING).
        Activity.OFF: ("standby",),
    }
)
# A self-made activity entity next to a template without words (see
# Template.parse_activity): the words without EMS-ESP's index numbers, which
# mean nothing there.
SELF_MADE_ACTIVITY = {
    word: a for word, a in EMS_ESP_ACTIVITY.items() if not word.isdigit()
}

# Keys after "<device>_": current names (EMS-ESP >= 3.7, "dhw_…") first, then
# the 3.6-compatible formats ("…ww", "ww…"); within each, the counters in
# 0.01 kWh (telegrams 0x4AE/0x4AF) before the whole-kWh ones (0x494/0x495).
_S, _B = "sensor", "binary_sensor"
EMS_ESP = Template(
    key="ems_esp",
    label="EMS-ESP",
    platform="mqtt",
    # Bosch Compress 5800i/6800i AW: expansion vessel pre-pressure 0.75 bar
    # as delivered (installation manual 6721872430, 2023/06, 7.5), + 0.3 bar.
    min_system_pressure=1.05,
    # "[<prefix>_]boiler_<key>"; the prefix is the MQTT base of the
    # "multiple instances" format. Keys are short names ("nrgheat"); the
    # format "single instance, long names (v3.4)" uses the English full name
    # instead (mqtt.cpp, entity_format 0: spaces to "_", lower case, DHW
    # values "dhw_<name>"), listed after each short name ("energy_heating").
    id_format=r"(?:(?P<prefix>(?!boiler_).+?)_)?boiler_(?P<key>.+)",
    signals={
        Signal.HEAT_HEATING: (
            (_S, "nrgheat"),
            (_S, "energy_heating"),
            (_S, "nrgsuppheating"),
            (_S, "total_energy_supplied_heating"),
        ),
        Signal.HEAT_DHW: (
            (_S, "dhw_nrg"),
            (_S, "dhw_energy"),
            (_S, "nrgww"),
            (_S, "dhw_nrgsupp"),
            (_S, "dhw_total_energy_warm_supplied"),
            (_S, "nrgsuppww"),
        ),
        Signal.HEAT_COOLING: (
            (_S, "nrgcool"),
            (_S, "energy_cooling"),
            (_S, "nrgsuppcooling"),
            (_S, "total_energy_supplied_cooling"),
        ),
        Signal.ELEC_HEATING: (
            (_S, "meterheat"),
            (_S, "meter_heating"),
            (_S, "nrgconscompheating"),
            (_S, "energy_consumption_compressor_heating"),
        ),
        Signal.ELEC_DHW: (
            (_S, "dhw_meter"),
            (_S, "wwmeter"),
            (_S, "dhw_nrgconscomp"),
            (_S, "dhw_energy_consumption_compressor"),
            (_S, "nrgconscompww"),
        ),
        Signal.ELEC_COOLING: (
            (_S, "metercool"),
            (_S, "meter_cooling"),
            (_S, "nrgconscompcooling"),
            (_S, "energy_consumption_compressor_cooling"),
        ),
        # The backup heater per mode in 0.01 kWh (telegram 0x4AF offsets 28
        # and 36, emsesp/EMS-ESP32#3325, from 3.9.0-dev.23 on), else in whole
        # kWh. The whole-kWh counters are aliases: their statistics reach
        # further back. "metereheat" in the DHW tag is not in mqtt.cpp's
        # dhw_old list, so it has no 3.6 name with "ww".
        Signal.AUX_HEATING: (
            (_S, "metereheatheat"),
            (_S, "meter_e-heater_heating"),
            (_S, "auxelecheatnrgconsheating"),
            (_S, "aux_elec._heater_energy_consumption_heating"),
        ),
        Signal.AUX_DHW: (
            (_S, "dhw_metereheat"),
            (_S, "dhw_meter_e-heater"),
            (_S, "dhw_auxelecheatnrgcons"),
            (_S, "dhw_aux_elec._heater_energy_consumption"),
            (_S, "auxelecheatnrgconsww"),
        ),
        Signal.COMPRESSOR: (
            (_B, "hpcompon"),
            (_B, "hp_compressor"),
        ),
        Signal.ACTIVITY: (
            (_S, "hpactivity"),
            (_S, "compressor_activity"),
        ),
        Signal.STARTS_TOTAL: (
            (_S, "totalcompstarts"),
            (_S, "total_compressor_control_starts"),
        ),
        # Heating only (0x495): run time in minutes and starts; the look-back
        # of run time per outdoor class (duty.py).
        Signal.RUNTIME_HEATING: ((_S, "uptimecompheating"),),
        Signal.STARTS_HEATING: ((_S, "heatingstarts"),),
        Signal.OUTDOOR_TEMP: (
            (_S, "outdoortemp"),
            (_S, "outside_temperature"),
        ),
        Signal.FLOW_TEMP: (
            (_S, "hptc1"),
            (_S, "heat_carrier_forward_(tc1)"),
        ),
        Signal.RETURN_TEMP: (
            (_S, "hptc0"),
            (_S, "heat_carrier_return_(tc0)"),
        ),
        Signal.FLOW_RATE: (
            (_S, "pc0flow"),
            (_S, "flow_pc0"),
        ),
        # System pressure in bar (pressure, measurement; Andy's registry and
        # the long-name fixture, 2026-11-13).
        Signal.SYSTEM_PRESSURE: (
            (_S, "syspress"),
            (_S, "system_pressure"),
        ),
        # Storage temperature, 3.7+ name first.
        Signal.DHW_TEMP: (
            (_S, "dhw_curtemp"),
            (_S, "dhw_current_intern_temperature"),
            (_S, "wwcurtemp"),
        ),
    },
    required=(Signal.COMPRESSOR, Signal.HEAT_HEATING, Signal.ELEC_HEATING),
    activity_values=EMS_ESP_ACTIVITY,
    # Same telegram field, 3.7+ name vs. 3.6-compatible name (mqtt.cpp,
    # dhw_old). Observed: after a change of the format setting both exist
    # with equal values, the old one with statistics reaching further back.
    aliases={
        "dhw_nrg": ("nrgww",),
        "dhw_meter": ("wwmeter",),
        "dhw_nrgsupp": ("nrgsuppww",),
        "dhw_nrgconscomp": ("nrgconscompww",),
        "dhw_auxelecheatnrgcons": ("auxelecheatnrgconsww",),
        "nrgww": ("dhw_nrg",),
        "wwmeter": ("dhw_meter",),
        "nrgsuppww": ("dhw_nrgsupp",),
        "nrgconscompww": ("dhw_nrgconscomp",),
        "auxelecheatnrgconsww": ("dhw_auxelecheatnrgcons",),
        # Backup heater: the same counter in whole kWh (all names of it).
        "metereheatheat": ("auxelecheatnrgconsheating",),
        "meter_e-heater_heating": ("aux_elec._heater_energy_consumption_heating",),
        "dhw_metereheat": ("dhw_auxelecheatnrgcons", "auxelecheatnrgconsww"),
        "dhw_meter_e-heater": ("dhw_aux_elec._heater_energy_consumption",),
    },
)


# EMS-ESP device "heatpump" (EMSdevice::DeviceType::HEATPUMP, device_library.h:
# 252 "HP Module", 248 "Hybrid Manager HM200", 16 "CSH5800iG"; heatpump.cpp).
# Seen on a hybrid system (oil boiler Logano GB125 as device "boiler" plus
# HM200.2, EMS-ESP 3.8.6, simon42 95035, 2026-11-06; the same pair in
# EMS-ESP32#3196): the heat pump's counters sit on "heatpump", the device
# "boiler" is the boiler. Keys therefore carry their device ("heatpump_…",
# "boiler_…"), one heat pump per MQTT prefix.
# - Heat pump: the boiler device's short names (telegrams 0x4AE/0x4AF), in
#   the DHW tag without 3.6 names (mqtt.cpp converts only boiler and
#   thermostat). Compressor only as speed in %; activity enum_hpactivity1
#   with other indexes than enum_hpactivity (locale_common.h): 0 off,
#   1 heating, 2 hot water, 3 defrost, 4 compressor alarm.
# - Boiler: the heat it reports, "nrgheat2"/"nrg2" (telegram 0x3B, Buderus
#   "Abgegebene Energie", EMS-ESP32#1701), and its fuel "gasmeterheat"/
#   "gasmeter" (0x2E, on Hs per the Buderus supplement 6721828053, also for
#   oil). Never "nrgheat"/"nrg" of the boiler: EMS-ESP calculates those from
#   modulation x nominal power. Outdoor and storage temperature are the
#   boiler's too. A boiler device that is itself a heat pump has none of
#   these (boiler.cpp registers them only `if (!isHeatPump())`).
EMS_ESP_HEATPUMP_ACTIVITY = {
    **SELF_MADE_ACTIVITY,
    "0": Activity.OFF,
    "1": Activity.HEATING,
    "2": Activity.DHW,
    "3": Activity.DEFROST,
    "4": Activity.OTHER,
}
EMS_ESP_HEATPUMP = Template(
    key="ems_esp_heatpump",
    label="EMS-ESP Heatpump (HM200, HP Module)",
    platform="mqtt",
    id_format=r"(?:(?P<prefix>(?!heatpump_|boiler_).+?)_)?(?P<key>(?:heatpump|boiler)_.+)",
    signals={
        Signal.HEAT_HEATING: (
            (_S, "heatpump_nrgheat"),
            (_S, "heatpump_energy_heating"),
        ),
        # Last: "el. Erzeugung" (0x13B), equal to the heat on a real HM200
        # (1313.5 to 1313.4 kWh, heating 7843.5 to 7843.6), for when the
        # user disabled dhw_energy (forum 07.11.). Long name only, its short
        # name is unknown.
        Signal.HEAT_DHW: (
            (_S, "heatpump_dhw_nrg"),
            (_S, "heatpump_dhw_energy"),
            (_S, "heatpump_dhw_el_generation"),
        ),
        Signal.ELEC_HEATING: (
            (_S, "heatpump_meterheat"),
            (_S, "heatpump_meter_heating"),
        ),
        Signal.ELEC_DHW: ((_S, "heatpump_dhw_meter"),),
        Signal.AUX_TOTAL: (
            (_S, "heatpump_metereheat"),
            (_S, "heatpump_meter_e-heater"),
        ),
        Signal.COMPRESSOR: (
            (_S, "heatpump_hpcompspd"),
            (_S, "heatpump_compressor_speed"),
        ),
        Signal.ACTIVITY: (
            (_S, "heatpump_hpactivity"),
            (_S, "heatpump_compressor_activity"),
        ),
        # Short name (MQTT format "short names") and long name ("long
        # names", unique id from the English full name), as in Signal.HEAT_*.
        Signal.FLOW_TEMP: (
            (_S, "heatpump_curflowtemp"),
            (_S, "heatpump_current_flow_temperature"),
        ),
        Signal.RETURN_TEMP: (
            (_S, "heatpump_rettemp"),
            (_S, "heatpump_return_temperature"),
        ),
        Signal.OUTDOOR_TEMP: (
            (_S, "boiler_outdoortemp"),
            (_S, "boiler_outside_temperature"),
        ),
        Signal.DHW_TEMP: (
            (_S, "boiler_dhw_curtemp"),
            (_S, "boiler_dhw_current_intern_temperature"),
            (_S, "boiler_wwcurtemp"),
        ),
        Signal.BOILER_HEAT_HEATING: (
            (_S, "boiler_nrgheat2"),
            (_S, "boiler_energy_heating_2"),
        ),
        Signal.BOILER_HEAT_DHW: (
            (_S, "boiler_dhw_nrg2"),
            (_S, "boiler_dhw_energy_2"),
            (_S, "boiler_wwnrg2"),
        ),
        Signal.FUEL_HEATING: (
            (_S, "boiler_gasmeterheat"),
            (_S, "boiler_gas_meter_heating"),
        ),
        Signal.FUEL_DHW: (
            (_S, "boiler_dhw_gasmeter"),
            (_S, "boiler_dhw_gas_meter"),
            (_S, "boiler_wwgasmeter"),
        ),
    },
    required=(Signal.COMPRESSOR, Signal.HEAT_HEATING, Signal.ELEC_HEATING),
    activity_values=EMS_ESP_HEATPUMP_ACTIVITY,
    # Same telegram field, 3.7+ name vs. 3.6-compatible name (boiler only).
    aliases={
        "boiler_dhw_curtemp": ("boiler_wwcurtemp",),
        "boiler_dhw_nrg2": ("boiler_wwnrg2",),
        "boiler_dhw_gasmeter": ("boiler_wwgasmeter",),
    },
    experimental=True,
)


# Compressor status of the Bosch PointT cloud (/heatSources/compressor/status,
# K40 gateways), the same words as EMS-ESP's hpactivity. Read by BassXT/buderus
# and, from bosch_homecom PR #217 (homecom_alt PR #151) on, by bosch_homecom.
POINTT_ACTIVITY: dict[str, Activity | None] = {
    "off": Activity.OFF,
    "heating": Activity.HEATING,
    "cooling": Activity.COOLING,
    "dhw": Activity.DHW,
    "defrost": Activity.DEFROST,
    "pool": Activity.OTHER,
    "pool_heat": Activity.OTHER,
    "alarm": Activity.OTHER,
}

# Bosch HomeCom (bosch_homecom, checked v1.5.2 to v1.6.1): unique ids
# "<gateway id>-<key>". The energy per mode is today's sum of the cloud's
# hourly values (disabled by default in bosch_homecom). The activity
# ("compressor_status", cloud only, about a minute late) exists from
# bosch_homecom 1.6.1 on (PR #217); without it there are no defrosts and no
# mode of a run, and an existing entry takes it over once it appears
# (adopt.py). The pump volume flow is left out: up to 1.6.0 it reports
# "L/min" but delivers l/h (fixed in 1.6.1, PR #212). Sources:
# docs/ENTWICKLUNG.md, section 4.
BOSCH_HOMECOM = Template(
    key="bosch_homecom",
    label="Bosch HomeCom",
    platform="bosch_homecom",
    signals={
        Signal.HEAT_HEATING: ((_S, "heat_produced_ch"),),
        Signal.HEAT_DHW: ((_S, "heat_produced_dhw"),),
        Signal.HEAT_COOLING: ((_S, "heat_produced_cooling"),),
        Signal.ELEC_HEATING: ((_S, "energy_compressor_ch"),),
        Signal.ELEC_DHW: ((_S, "energy_compressor_dhw"),),
        Signal.ELEC_COOLING: ((_S, "energy_compressor_cooling"),),
        Signal.AUX_HEATING: ((_S, "energy_eheater_ch"),),
        Signal.AUX_DHW: ((_S, "energy_eheater_dhw"),),
        # Local speed first (about a minute late), the cloud modulation else.
        Signal.COMPRESSOR: (
            (_S, "local_compressor_speed"),
            (_S, "compressor_modulation"),
        ),
        Signal.ACTIVITY: ((_S, "compressor_status"),),
        # Local refrigerant status (bosch_homecom 1.6.3 on, local access):
        # stands in while the cloud status is unknown, e.g. after a lost
        # SingleKey sign-in (activity.local_activity).
        Signal.ACTIVITY_LOCAL: ((_S, "local_refrigerant_status"),),
        Signal.STARTS_TOTAL: ((_S, "compressor_starts"),),
        Signal.OUTDOOR_TEMP: ((_S, "outdoor_temp"),),
        Signal.FLOW_TEMP: ((_S, "supply_temperature"),),
        Signal.RETURN_TEMP: ((_S, "return_temperature"),),
        Signal.DHW_TEMP: ((_S, "dhw1"),),
    },
    required=(Signal.COMPRESSOR, Signal.HEAT_HEATING, Signal.ELEC_HEATING),
    activity_values=POINTT_ACTIVITY,
    day_values=True,
)


def adds_aux_heat(
    template: Template | None, heat_platforms: Iterable[str | None]
) -> bool:
    """Whether the template adds the backup heater's heat by itself: it
    leaves the heater out of its heat (Template.heat_excludes_aux) and every
    mapped heat meter comes from its platform (`heat_platforms`: the
    platform of each, None when not in the registry)."""
    platforms = list(heat_platforms)
    return bool(
        template
        and template.heat_excludes_aux
        and platforms
        and all(p == template.platform for p in platforms)
    )


def own_heat_meter(
    template: Template | None, heat_platforms: Iterable[str | None]
) -> bool:
    """Whether a mapped heat meter is not the template's (own mapping, or a
    meter swapped in): only the user knows whether it sees the backup heater,
    so the summary of the settings points to the option "add_aux_heat"."""
    platforms = list(heat_platforms)
    return bool(platforms) and (
        template is None or any(p != template.platform for p in platforms)
    )


def find(template: Template, entries: Iterable[RegistryEntry]) -> list[Match]:
    """Heat pumps of `template` among the registry entries, one per prefix."""
    entries = list(entries)
    by_prefix = template.group(entries)
    # Unavailable entries, only for the signals where that means no value.
    spare = template.group(
        [e._replace(usable=True) for e in entries if e.unavailable and not e.usable]
    )

    matches = []
    for prefix, found in sorted(by_prefix.items()):
        entities: dict[Signal, str] = {}
        history: dict[Signal, list[str]] = {}
        for signal, candidates in template.signals.items():
            pool = found
            chosen = next((c for c in candidates if c in found), None)
            if chosen is None and signal in NO_VALUE_UNAVAILABLE:
                pool = spare.get(prefix, {})
                chosen = next((c for c in candidates if c in pool), None)
            if chosen is None:
                continue
            entities[signal] = pool[chosen]
            domain, key = chosen
            if others := [
                found[(domain, alias)]
                for alias in template.aliases.get(key, ())
                if (domain, alias) in found
            ]:
                history[signal] = others
        if all(s in entities for s in template.required):
            matches.append(Match(template, prefix, entities, history))
    return matches
