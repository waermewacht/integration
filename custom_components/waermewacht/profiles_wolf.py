"""Source template for Wolf CHA heat pumps via Wolf SmartSet (core `wolflink`).

Pure Python, no Home Assistant imports. Derived on 2026-12-21 from the
source code of HA core's wolflink (dev, sensor.py, const.py, coordinator.py,
__init__.py) and its library wolf-comm (janrothkegel/wolf-comm 0.0.55,
commit 0c0100e, 2026-12-20; HA pins 0.0.52), with the parameter list of a
real CHA-07 that wolf-comm ships (parameters-examples/heatpumpparameter.json),
not from an installation of our own: experimental until a report confirms it
(issue #20).

Unique ids (sensor.py): "<system id>:<parameter id>". The parameter id is the
Wolf PTID (six digits for the CHA, "270xxx"; the same numbers ism7mqtt uses)
followed by five digits (mostly "00001"; "00000" on other modules), e.g.
"27005900001" for "Energiemenge HZ". Names come in the language of the Wolf
portal and may be prefixed, so the template matches the PTID, never the name.

wolflink reads the parameters of the portal's normal (non-expert) view every
60 s. For the CHA-07 they include the heat per mode as counters in kWh
(EnergyParameter: total_increasing), the compressor frequency in Hz, the
operating mode of the unit as a list text, temperatures, flow and pressure.
Not in that view: the compressor on/off state (270017) and the start counter
(270025); the template still lists them in case a portal shows them (start
counter: a plain value without state class, so no look-back of starts).
Electricity exists only as power (270049 "Leistungsaufnahme (WP + EHZ)", kW,
heat pump and backup heater) and as day, month and year sums (270160 ff.,
whole kWh): no counter Wärmewacht can book. The user adds a meter of their
own (or an Integral helper of 270049) as "compressor electricity total";
it includes the backup heater, so the heater fields stay empty.

Flow temperature: "Kesseltemperatur" (270006, T_Kessel) is the flow sensor
of the indoor unit (CHA-07/10 manual, section 3.1 "Bauteile Inneneinheit":
"Vorlauftemperaturfühler (T_Kessel/ Kesseltemperatur)"). "Sammlertemperatur"
(270029) sits in the flow of a separation buffer, "Vorlauftemperatur"
(360011) belongs to a mixer module (PTID 360xxx): neither is used.
Whether "Energiemenge HZ/WW" includes the heat of the backup heater is not
documented; assumed, as for the other templates.
"""

from __future__ import annotations

from .model import Activity, Signal
from .profiles import Template, _words

# "Betriebsart Heizgerät" (270050), list texts of the CHA-07. wolflink turns
# a text into a translation key where const.STATES knows it ("Heizbetrieb" ->
# "heizbetrieb", "Warmwasser", "Standby", "Antilegionellenfunktion") and
# keeps the text otherwise ("Abtaubetrieb", "Aktive Kühlung"); both compare
# in lower case. Run-on phases (pump only) are standstill. Frost protection,
# low flow, preheating, tests, cascade, building management, pump down and
# pool stay OTHER: the energy stays with the mode before.
WOLF_ACTIVITY = _words(
    {
        Activity.HEATING: ("Heizbetrieb",),
        Activity.DHW: ("Warmwasser", "Antilegionellenfunktion"),
        Activity.COOLING: ("Aktive Kühlung",),
        Activity.DEFROST: ("Abtaubetrieb",),
        Activity.OFF: ("Standby", "HZ-Nachlauf", "WW-Nachlauf", "Nachlauf K"),
    }
)

_S = "sensor"
WOLF = Template(
    experimental=True,
    key="wolf",
    label="Wolf (Wolf SmartSet)",
    platform="wolflink",
    # "<system id>:<PTID><5 digits>"; the PTID has five or six digits.
    id_format=r"(?P<prefix>\d+):(?P<key>\d{5,6})\d{5}",
    signals={
        Signal.HEAT_HEATING: ((_S, "270059"),),  # Energiemenge HZ
        Signal.HEAT_DHW: ((_S, "270060"),),  # Energiemenge WW
        Signal.HEAT_COOLING: ((_S, "270061"),),  # Energiemenge Kühl.
        # Verdichterfrequenz (Hz, 0 while it stands), else Verdichter Aus/Ein
        # (state "aus"/"ein").
        Signal.COMPRESSOR: ((_S, "270048"), (_S, "270017")),
        Signal.ACTIVITY: ((_S, "270050"),),  # Betriebsart Heizgerät
        Signal.STARTS_TOTAL: ((_S, "270025"),),  # Verdichterstarts
        Signal.OUTDOOR_TEMP: ((_S, "270005"),),  # Außentemperatur
        Signal.FLOW_TEMP: ((_S, "270006"),),  # Kesseltemperatur (T_Kessel)
        Signal.RETURN_TEMP: ((_S, "270009"),),  # Rücklauftemperatur
        Signal.FLOW_RATE: ((_S, "270028"),),  # Heizkreisdurchfluss, L/min
        Signal.DHW_TEMP: ((_S, "270007"),),  # Warmwassertemperatur
        Signal.SYSTEM_PRESSURE: ((_S, "270030"),),  # Anlagendruck
    },
    required=(Signal.COMPRESSOR, Signal.HEAT_HEATING),
    activity_values=WOLF_ACTIVITY,
)
