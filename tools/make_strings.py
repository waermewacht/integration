"""Generate strings.json, translations/en.json, de.json and icons.json for Wärmewacht."""

import copy
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) / "custom_components" / "waermewacht"

PERIODS = {
    "today": ("today", "heute"),
    "yesterday": ("yesterday", "gestern"),
    "month": ("month", "Monat"),
    "season": ("season", "Saison"),
    "total": ("total", "gesamt"),
}
SCOPES = {
    # Short names: lists cut longer ones before the period.
    "heating": ("COP heating", "AZ Heizen", "mdi:heat-pump-outline"),
    "dhw": ("COP hot water", "AZ Warmwasser", "mdi:water-boiler"),
    "combined": ("COP heating+DHW", "AZ Heizen+WW", "mdi:heat-pump"),
    "cooling": ("EER cooling", "EER Kühlen", "mdi:snowflake"),
}
SENSORS = {
    "heat_heating": ("Heat heating", "Wärme Heizen", "mdi:fire"),
    "heat_dhw": ("Heat hot water", "Wärme Warmwasser", "mdi:water-boiler"),
    "heat_cooling": (
        "Heat removed cooling",
        "Wärme Kühlen",
        "mdi:snowflake-thermometer",
    ),
    "electricity_heating": (
        "Electricity heating",
        "Strom Heizen",
        "mdi:lightning-bolt",
    ),
    "electricity_dhw": (
        "Electricity hot water",
        "Strom Warmwasser",
        "mdi:lightning-bolt",
    ),
    "electricity_cooling": (
        "Electricity cooling",
        "Strom Kühlen",
        "mdi:lightning-bolt",
    ),
    "standby": ("Standby electricity", "Strom Stillstand", "mdi:power-sleep"),
    "cost_today": ("Electricity cost today", "Stromkosten heute", "mdi:currency-eur"),
    "cost_yesterday": (
        "Electricity cost yesterday",
        "Stromkosten gestern",
        "mdi:currency-eur",
    ),
    "cost_month": ("Electricity cost month", "Stromkosten Monat", "mdi:currency-eur"),
    "cost_season": (
        "Electricity cost season",
        "Stromkosten Saison",
        "mdi:currency-eur",
    ),
    "heat_cost_season": (
        "Heat cost per kWh season",
        "Wärmekosten je kWh Saison",
        "mdi:cash",
    ),
    "gas_savings_season": (
        "Savings vs. old boiler season",
        "Ersparnis ggü. altem Kessel Saison",
        "mdi:piggy-bank-outline",
    ),
    "performance_curve_heating": (
        "Performance curve heating",
        "AZ-Kennlinie Heizen",
        "mdi:chart-bell-curve-cumulative",
    ),
    "heat_load_per_kelvin": (
        "Heat load per kelvin",
        "Heizlast je Kelvin",
        "mdi:home-thermometer-outline",
    ),
    "heat_load_design": (
        "Heat load at design temperature",
        "Heizlast bei Normaußentemperatur",
        "mdi:home-thermometer",
    ),
    "heating_limit": (
        "Heating limit",
        "Heizgrenze",
        "mdi:thermometer-chevron-up",
    ),
    "starts_today": ("Starts today", "Starts heute", "mdi:counter"),
    "starts_yesterday": ("Starts yesterday", "Starts gestern", "mdi:counter"),
    "starts_per_year": ("Starts per year", "Starts pro Jahr", "mdi:counter"),
    "starts_total": ("Starts total", "Starts gesamt", "mdi:counter"),
    "starts_season": ("Starts season", "Starts Saison", "mdi:counter"),
    "runtime_today": ("Run time today", "Laufzeit heute", "mdi:timer-outline"),
    "run_minutes_today": (
        "Run time per start today",
        "Laufzeit pro Start heute",
        "mdi:timer-sand",
    ),
    "run_minutes_week": (
        "Run time per start 7 days",
        "Laufzeit pro Start 7 Tage",
        "mdi:timer-sand",
    ),
    "run_minutes_month": (
        "Run time per start month",
        "Laufzeit pro Start Monat",
        "mdi:timer-sand",
    ),
    "short_runs_today": (
        "Short runs today",
        "Kurzläufe heute",
        "mdi:timer-alert-outline",
    ),
    "shortest_pause_today": (
        "Shortest pause today",
        "Kürzeste Pause heute",
        "mdi:pause-circle-outline",
    ),
    "defrosts_today": ("Defrosts today", "Abtauungen heute", "mdi:snowflake-melt"),
    "aux_share_month": (
        "Backup heater share month",
        "Heizstab-Anteil Monat",
        "mdi:heating-coil",
    ),
    "aux_share_season": (
        "Backup heater share season",
        "Heizstab-Anteil Saison",
        "mdi:heating-coil",
    ),
    "aux_share_heating_month": (
        "Backup heater share heating month",
        "Heizstab-Anteil Heizen Monat",
        "mdi:heating-coil",
    ),
    "aux_share_heating_season": (
        "Backup heater share heating season",
        "Heizstab-Anteil Heizen Saison",
        "mdi:heating-coil",
    ),
    "aux_share_dhw_month": (
        "Backup heater share hot water month",
        "Heizstab-Anteil Warmwasser Monat",
        "mdi:heating-coil",
    ),
    "aux_share_dhw_season": (
        "Backup heater share hot water season",
        "Heizstab-Anteil Warmwasser Saison",
        "mdi:heating-coil",
    ),
    "standby_power_7d": (
        "Standby power 7 days",
        "Stillstand-Leistung 7 Tage",
        "mdi:power-sleep",
    ),
    "spread_today": (
        "Flow-return spread today",
        "Spreizung heute",
        "mdi:thermometer-lines",
    ),
    "flow_temp_today": (
        "Flow temperature today",
        "Vorlauftemperatur heute",
        "mdi:thermometer-water",
    ),
    "spread_7d": (
        "Flow-return spread 7 days",
        "Spreizung 7 Tage",
        "mdi:arrow-expand-vertical",
    ),
    "continuous_below": (
        "Runs continuously below",
        "Läuft durch unter",
        "mdi:sine-wave",
    ),
    "short_runs_from": (
        "Short runs from",
        "Kurzläufe ab",
        "mdi:timer-sand",
    ),
    "efficiency_factor": (
        "Carnot efficiency heating season",
        "Gütegrad Heizen Saison",
        "mdi:speedometer",
    ),
    "lower_flow_saving": (
        "Heating curve 2 K lower",
        "Heizkurve 2 K tiefer",
        "mdi:thermometer-minus",
    ),
    "oversize_factor": (
        "Power per heat load",
        "Leistung je Heizlast",
        "mdi:resize",
    ),
    "flow_at_zero": (
        "Flow temperature at 0 °C",
        "Vorlauf bei 0 °C",
        "mdi:chart-line-variant",
    ),
    "degree_days_season": (
        "Degree days season",
        "Gradtage Saison",
        "mdi:thermometer-minus",
    ),
    "heat_per_degree_day_season": (
        "Heat per degree day season",
        "Wärme je Gradtag Saison",
        "mdi:home-thermometer-outline",
    ),
    "ratio_dhw_last_charge": (
        "COP hot water last charge",
        "AZ Warmwasser letzte Ladung",
        "mdi:water-boiler",
    ),
    "ratio_dhw_charges_30d": (
        "COP hot water charges 30 days",
        "AZ Warmwasser-Ladungen 30 Tage",
        "mdi:water-boiler",
    ),
    "dhw_colder_saving": (
        "Hot water 2 K colder",
        "Warmwasser 2 K kälter",
        "mdi:thermometer-minus",
    ),
    "last_disinfection": (
        "Last thermal disinfection",
        "Letzte thermische Desinfektion",
        "mdi:bacteria-outline",
    ),
    # Gas boiler entry (gas_sensor.py).
    "gas_heat_load_per_kelvin": (
        "Heat load per kelvin",
        "Heizlast je Kelvin",
        "mdi:home-thermometer-outline",
    ),
    "gas_heat_load_design": (
        "Heat load at design temperature",
        "Heizlast bei Normaußentemperatur",
        "mdi:home-thermometer",
    ),
    "gas_heating_limit": (
        "Heating limit",
        "Heizgrenze",
        "mdi:thermometer-chevron-up",
    ),
    "gas_heat_per_degree_day": (
        "Heat per degree day",
        "Wärme je Gradtag",
        "mdi:chart-bell-curve-cumulative",
    ),
    "gas_dhw_share": ("Hot water share", "Warmwasseranteil", "mdi:water-boiler"),
    "gas_flow_at_zero": (
        "Flow temperature at 0 °C",
        "Vorlauf bei 0 °C",
        "mdi:chart-line-variant",
    ),
    "gas_flow_at_design": (
        "Flow temperature at design temperature",
        "Vorlauf bei Normaußentemperatur",
        "mdi:thermometer-high",
    ),
    "gas_consumption_year": ("Gas 365 days", "Gas 365 Tage", "mdi:fire"),
    "gas_cost_year": ("Gas cost 365 days", "Gaskosten 365 Tage", "mdi:cash"),
    # Burner counters (burner.py), gas and oil.
    "gas_burner_starts_per_day": (
        "Burner starts per day",
        "Brennerstarts je Tag",
        "mdi:counter",
    ),
    "gas_burner_hours_per_day": (
        "Burner run time per day",
        "Brennerlaufzeit je Tag",
        "mdi:timer-outline",
    ),
    "gas_burner_minutes_per_start": (
        "Run time per burner start",
        "Laufzeit je Brennerstart",
        "mdi:timer-sand",
    ),
    "gas_burner_starts_per_hour": (
        "Starts per burner hour",
        "Starts je Brennerstunde",
        "mdi:repeat",
    ),
}
# Sensors of a hybrid system (boiler next to the heat pump).
HYBRID_SENSORS = {
    "boiler_heat_heating": ("Boiler heat heating", "Wärme Kessel Heizen", "mdi:fire"),
    "boiler_heat_dhw": ("Boiler heat hot water", "Wärme Kessel Warmwasser", "mdi:fire"),
    "fuel_heating": (
        "Boiler fuel heating",
        "Brennstoff Kessel Heizen",
        "mdi:fire-circle",
    ),
    "fuel_dhw": (
        "Boiler fuel hot water",
        "Brennstoff Kessel Warmwasser",
        "mdi:fire-circle",
    ),
    "heat_pump_share_month": (
        "Heat pump share heating month",
        "Anteil Wärmepumpe Heizen Monat",
        "mdi:heat-pump",
    ),
    "heat_pump_share_season": (
        "Heat pump share heating season",
        "Anteil Wärmepumpe Heizen Saison",
        "mdi:heat-pump",
    ),
}
BINARY = {
    "cycling_problem": ("Conspicuous cycling", "Auffälliges Takten", "mdi:sine-wave"),
    "efficiency_drop": (
        "Efficiency dropped",
        "Effizienz gesunken",
        "mdi:trending-down",
    ),
    "aux_mild_weather": (
        "Backup heater on mild days",
        "Heizstab bei milder Witterung",
        "mdi:heating-coil",
    ),
    "aux_dhw_charges": (
        "Backup heater in hot water charges",
        "Heizstab bei Warmwasserladungen",
        "mdi:water-boiler-alert",
    ),
    "dhw_efficiency_drop": (
        "Hot water efficiency below last year",
        "Warmwasser-Effizienz unter Vorjahr",
        "mdi:water-thermometer-outline",
    ),
    "status_messages": (
        "Conspicuous status messages",
        "Auffällige Statusmeldungen",
        "mdi:message-alert-outline",
    ),
    "pressure_drop": (
        "System pressure dropped",
        "Anlagendruck gesunken",
        "mdi:gauge-low",
    ),
    "heating_curve_high": (
        "Heating curve higher than needed",
        "Heizkurve höher als nötig",
        "mdi:chart-bell-curve",
    ),
}
# Status sensors of the checks: (en, de, icon) and their states.
STATUS = {
    "cycling_problem": ("Check cycling", "Befund Takten", "mdi:sine-wave"),
    "efficiency_drop": ("Check efficiency", "Befund Effizienz", "mdi:trending-down"),
    "aux_mild_weather": (
        "Check backup heater mild days",
        "Befund Heizstab milde Tage",
        "mdi:heating-coil",
    ),
    "aux_dhw_charges": (
        "Check backup heater hot water",
        "Befund Heizstab Warmwasser",
        "mdi:water-boiler-alert",
    ),
    "dhw_efficiency_drop": (
        "Check hot water vs. last year",
        "Befund Warmwasser Vorjahr",
        "mdi:water-thermometer-outline",
    ),
    "status_messages": (
        "Check status messages",
        "Befund Statusmeldungen",
        "mdi:message-alert-outline",
    ),
    "pressure_drop": (
        "Check system pressure",
        "Befund Anlagendruck",
        "mdi:gauge-low",
    ),
    "heating_curve_high": (
        "Check heating curve",
        "Befund Heizkurve",
        "mdi:chart-bell-curve",
    ),
}
STATUS_STATES = {
    "ok": ("Fine", "In Ordnung"),
    "problem": ("Conspicuous", "Auffällig"),
    "not_analysed_yet": ("Not analysed yet", "Noch nicht ausgewertet"),
    "no_previous_season": ("No previous season yet", "Noch keine Vorsaison"),
    "no_previous_year": ("No previous year yet", "Noch kein Vorjahr"),
    "too_few_classes": (
        "Too little comparable weather",
        "Zu wenig vergleichbares Wetter",
    ),
    "too_few_days": ("Too few days", "Zu wenige Tage"),
    "too_little_electricity": ("Too little electricity", "Zu wenig Strom"),
    "too_few_charges": ("Too few charges", "Zu wenige Ladungen"),
    "outside_previous_range": (
        "Flow or weather unlike the previous season",
        "Vorlauf oder Wetter anders als Vorsaison",
    ),
    "no_aux_counter": ("No backup heater meter", "Kein Heizstab-Zähler"),
    "no_outdoor_temp": ("No outdoor temperature", "Keine Außentemperatur"),
}
BUTTONS = {
    "issue_report": (
        "Report for a bug report",
        "Bericht für Fehlermeldung",
        "mdi:clipboard-text-outline",
    ),
    "rebuild_history": (
        "Recalculate look-back",
        "Rückblick neu berechnen",
        "mdi:history",
    ),
}

FIELDS = {
    "boiler_heat_heating": ("Boiler heat heating", "Wärme Kessel Heizen"),
    "boiler_heat_dhw": ("Boiler heat hot water", "Wärme Kessel Warmwasser"),
    "fuel_heating": ("Boiler fuel heating", "Brennstoff Kessel Heizen"),
    "fuel_dhw": ("Boiler fuel hot water", "Brennstoff Kessel Warmwasser"),
    "heat_heating": ("Heat produced heating (meter)", "Erzeugte Wärme Heizen (Zähler)"),
    "elec_heating": ("Compressor electricity heating", "Strom Kompressor Heizen"),
    "aux_heating": ("Backup heater heating", "Strom Heizstab Heizen"),
    "heat_dhw": (
        "Heat produced hot water (meter)",
        "Erzeugte Wärme Warmwasser (Zähler)",
    ),
    "elec_dhw": ("Compressor electricity hot water", "Strom Kompressor Warmwasser"),
    "aux_dhw": ("Backup heater hot water", "Strom Heizstab Warmwasser"),
    "heat_cooling": ("Heat removed cooling (meter)", "Wärme Kühlen (entzogen, Zähler)"),
    "elec_cooling": ("Compressor electricity cooling", "Strom Kompressor Kühlen"),
    "compressor": (
        "Compressor running (on/off or speed)",
        "Kompressor läuft (an/aus oder Drehzahl)",
    ),
    "activity": ("Activity", "Betriebsart (Aktivität)"),
    "starts_total": ("Compressor starts total", "Kompressorstarts gesamt"),
    "runtime_heating": (
        "Compressor run time heating (counter)",
        "Laufzeit Kompressor Heizen (Zähler)",
    ),
    "starts_heating": (
        "Compressor starts heating (counter)",
        "Kompressorstarts Heizen (Zähler)",
    ),
    "heat_total": (
        "Heat produced total (meter, only without per mode)",
        "Erzeugte Wärme gesamt (Zähler, nur ohne Aufteilung je Modus)",
    ),
    "elec_total": (
        "Compressor electricity total (only without per mode)",
        "Strom Kompressor gesamt (nur ohne Aufteilung je Modus)",
    ),
    "aux_total": (
        "Backup heater total (only without per mode)",
        "Strom Heizstab gesamt (nur ohne Aufteilung je Modus)",
    ),
    "outdoor_temp": ("Outdoor temperature", "Außentemperatur"),
    "flow_temp": ("Flow temperature", "Vorlauftemperatur"),
    "return_temp": ("Return temperature", "Rücklauftemperatur"),
    "flow_rate": ("Flow rate", "Durchfluss"),
    "system_pressure": ("System pressure", "Anlagendruck"),
    "source_temp": ("Source temperature (brine)", "Quelltemperatur (Sole)"),
    "dhw_temp": (
        "Hot water temperature (actual, tank)",
        "Warmwasser-Temperatur (Ist, Speicher)",
    ),
    "elec_defrost": ("Electricity defrost", "Strom Abtauen"),
    "elec_standby": ("Electricity standby", "Strom Stillstand"),
    "defrost_flag": ("Defrost running (on/off)", "Abtauen läuft (an/aus)"),
    "dhw_flag": ("Hot water running (on/off)", "Warmwasser läuft (an/aus)"),
    "cooling_flag": ("Cooling running (on/off)", "Kühlen läuft (an/aus)"),
    "heating_flag": ("Heating running (on/off)", "Heizen läuft (an/aus)"),
    "cooling_mode": (
        "Set operating mode (cooling?)",
        "Eingestellte Betriebsart (Kühlen?)",
    ),
}
# Help below a field of the setup form (data_description).
FIELD_HELP = {
    "boiler_heat_heating": (
        "Heat the boiler reports, with EMS-ESP usually …boiler_energy_heating_2 (Buderus “energy supplied”). Not …boiler_energy_heating without “_2”: EMS-ESP computes that one only from modulation × nominal power.",
        "Wärme, die der Kessel meldet, bei EMS-ESP meist …boiler_energy_heating_2 (Buderus „Abgegebene Energie“). Nicht …boiler_energy_heating ohne „_2“: Das rechnet EMS-ESP nur aus Modulation × Nennleistung.",
    ),
    "boiler_heat_dhw": (
        "With EMS-ESP usually …boiler_dhw_energy_2.",
        "Bei EMS-ESP meist …boiler_dhw_energy_2.",
    ),
    "fuel_heating": (
        "Fuel of the boiler in kWh (EMS-ESP: boiler_gasmeterheat, in HA usually …boiler_gas_meter_heating, also for oil). Used for the heat only without a heat counter.",
        "Brennstoff des Kessels in kWh (EMS-ESP: boiler_gasmeterheat, in HA meist …boiler_gas_meter_heating, auch bei Öl). Für die Wärme nur ohne Wärmezähler genutzt.",
    ),
    "fuel_dhw": (
        "EMS-ESP: boiler_dhw_gasmeter, in HA usually …boiler_dhw_gas_meter.",
        "EMS-ESP: boiler_dhw_gasmeter, in HA meist …boiler_dhw_gas_meter.",
    ),
    "elec_heating": (
        "Electricity of the compressor for heating, without the backup heater.",
        "Strom des Kompressors fürs Heizen, ohne Heizstab.",
    ),
    "aux_heating": (
        "Electricity of the backup heater for heating, if it is metered apart. If your heat meter does not measure the backup heater, then tick “Add the backup heater's heat” behind the cogwheel under “Limits and evaluation”.",
        "Strom des Heizstabs fürs Heizen, falls er getrennt gezählt wird. Misst dein Wärmezähler den Heizstab nicht mit, setz danach im Zahnrad unter „Grenzen und Auswertung“ das Häkchen „Wärme des Heizstabs dazuzählen“.",
    ),
    "aux_dhw": (
        "Electricity of the backup heater for hot water, if it is metered apart, e.g. a heating element in the hot water tank. If your heat meter does not measure the backup heater, then tick “Add the backup heater's heat” behind the cogwheel under “Limits and evaluation”.",
        "Strom des Heizstabs fürs Warmwasser, falls er getrennt gezählt wird, etwa ein Heizstab im Warmwasserspeicher. Misst dein Wärmezähler den Heizstab nicht mit, setz danach im Zahnrad unter „Grenzen und Auswertung“ das Häkchen „Wärme des Heizstabs dazuzählen“.",
    ),
    "dhw_temp": (
        "Actual temperature in the hot water tank, not the setpoint. Gives charges and disinfections.",
        "Ist-Temperatur im Warmwasserspeicher, nicht der Sollwert. Ergibt Ladungen und Desinfektionen.",
    ),
    "compressor": (
        'An on/off entity, or a number above 0 while the compressor runs (speed, frequency, modulation in %). Not a status text such as "heating": that belongs under Activity.',
        "Eine An/aus-Entität oder eine Zahl, die beim Lauf über 0 liegt (Drehzahl, Frequenz, Modulation in %). Kein Status-Text wie „heating“ – der gehört unter „Betriebsart“.",
    ),
    "activity": (
        'What the heat pump is doing (heating, hot water, defrost, ...), e.g. EMS-ESP "hpactivity". Gives defrosts and the mode of each run; without it runs are counted without a mode.',
        "Was die Wärmepumpe gerade tut (Heizen, Warmwasser, Abtauen …), z. B. EMS-ESP „hpactivity“. Ergibt Abtauungen und die Betriebsart jedes Laufs; ohne sie werden Läufe ohne Betriebsart gezählt.",
    ),
    "starts_total": (
        "The heat pump's own counter of compressor starts. Without it Wärmewacht counts starts from the setup on.",
        "Zähler der Kompressorstarts der Wärmepumpe selbst. Ohne ihn zählt Wärmewacht die Starts ab der Einrichtung.",
    ),
    "heat_total": (
        "One heat meter for heating and hot water (e.g. between heat pump and buffer tank). Wärmewacht books it to the mode running; needs the activity for hot water. Then leave the heat per mode empty; cooling keeps a meter of its own.",
        "Ein Wärmemengenzähler für Heizen und Warmwasser (z. B. zwischen Wärmepumpe und Pufferspeicher). Wärmewacht bucht ihn auf die laufende Betriebsart; für Warmwasser braucht es die Betriebsart. Dann die Wärme je Betriebsart leer lassen; Kühlen behält einen eigenen Zähler.",
    ),
    "elec_total": (
        "Only if the compressor electricity exists as one meter for all modes; then leave the fields per mode empty. If this meter also counts the backup heater (e.g. a meter in front of the whole heat pump), leave the backup heater fields empty.",
        "Nur, wenn es den Kompressorstrom nur als einen Zähler für alle Betriebsarten gibt; dann die Felder je Betriebsart leer lassen. Zählt dieser Zähler auch den Heizstab mit (etwa ein Zähler vor der ganzen Wärmepumpe), die Heizstab-Felder leer lassen.",
    ),
    "aux_total": (
        "Only if the backup heater exists as one meter for all modes; then leave the fields per mode empty. If your heat meter does not measure the backup heater, then tick “Add the backup heater's heat” behind the cogwheel under “Limits and evaluation”.",
        "Nur, wenn es den Heizstab nur als einen Zähler für alle Betriebsarten gibt; dann die Felder je Betriebsart leer lassen. Misst dein Wärmezähler den Heizstab nicht mit, setz danach im Zahnrad unter „Grenzen und Auswertung“ das Häkchen „Wärme des Heizstabs dazuzählen“.",
    ),
    "elec_defrost": (
        "Only if the heat pump meters this electricity apart (Lambda, iDM).",
        "Nur, wenn die Wärmepumpe diesen Strom getrennt zählt (Lambda, iDM).",
    ),
    "runtime_heating": (
        'The heat pump\'s own counter of compressor hours (or minutes) in heating, e.g. EMS-ESP "uptimecompheating", P1P2MQTT "Hours_Compressor_Heating". Only for the look-back of run time per outdoor temperature; without it the table starts with the setup.',
        "Zähler der Wärmepumpe für die Kompressor-Laufzeit im Heizbetrieb (Stunden oder Minuten), z. B. EMS-ESP „uptimecompheating“, P1P2MQTT „Hours_Compressor_Heating“. Nur für den Rückblick der Laufzeit je Außentemperatur; ohne ihn beginnt die Tabelle mit der Einrichtung.",
    ),
    "starts_heating": (
        'The heat pump\'s own counter of compressor starts in heating, e.g. EMS-ESP "heatingstarts". Only for the look-back of short runs, together with the run time; not a counter of all starts.',
        "Zähler der Wärmepumpe für die Kompressorstarts im Heizbetrieb, z. B. EMS-ESP „heatingstarts“. Nur für den Rückblick der Kurzläufe, zusammen mit der Laufzeit; kein Zähler aller Starts.",
    ),
    "elec_standby": (
        "Only if the heat pump meters this electricity apart (Lambda). Otherwise Wärmewacht separates standby itself.",
        "Nur, wenn die Wärmepumpe diesen Strom getrennt zählt (Lambda). Sonst trennt Wärmewacht den Stillstand selbst ab.",
    ),
    "outdoor_temp": (
        "Preferably the heat pump's own outdoor sensor; if it is in the sun, a nearby weather station.",
        "Am besten der Außenfühler der Wärmepumpe; liegt er in der Sonne, eine nahe Wetterstation.",
    ),
    "flow_temp": (
        "Flow at the heat pump's outlet, before a buffer tank or mixing valve – not the flow of a heating circuit; matching the return temperature. Carnot efficiency, spread and heating curve use it; with a buffer the heating curve thus also shows its overshoot.",
        "Vorlauf am Austritt der Wärmepumpe, vor Pufferspeicher oder Mischer – nicht der Vorlauf eines Heizkreises; passend zur Rücklauftemperatur. Gütegrad, Spreizung und Heizkurve rechnen damit; mit Puffer zeigt die Heizkurve so auch dessen Überhöhung.",
    ),
    "flow_rate": (
        'Flow through the heat pump (l/h, L/min, m³/h, ...), where flow and return temperature are measured – not the flow of a heating circuit; with Bosch/Buderus via EMS-ESP PC0, not PC1. Only for the notes "flow rate 0 while heating" and "flow rate implausible".',
        "Durchfluss durch die Wärmepumpe (l/h, L/min, m³/h …), dort, wo Vor- und Rücklauf gemessen werden – nicht der Durchfluss eines Heizkreises; bei Bosch/Buderus über EMS-ESP PC0, nicht PC1. Nur für die Hinweise „Durchfluss 0 beim Heizen“ und „Durchfluss unplausibel“.",
    ),
    "system_pressure": (
        'Pressure of the heating water in bar, e.g. EMS-ESP "syspress". Only for the check "System pressure dropped"; needs long-term statistics (state class measurement).',
        "Druck des Heizungswassers in bar, z. B. EMS-ESP „syspress“. Nur für den Befund „Anlagendruck gesunken“; braucht Langzeitstatistik (Zustandsklasse „measurement“).",
    ),
    "source_temp": (
        'Only for brine/water and water/water heat pumps: temperature of the source entering the heat pump (e.g. brine supply, primary circuit supply). The Carnot efficiency, "Heating curve 2 K lower" and "Hot water 2 K colder" then use it instead of the outdoor temperature; for the look-back with long-term statistics (state class measurement). Air/water: leave empty.',
        "Nur für Sole/Wasser- und Wasser/Wasser-Wärmepumpen: Temperatur der Quelle am Eintritt in die Wärmepumpe (z. B. Sole-Vorlauf, Primärkreis-Vorlauf). Gütegrad, „Heizkurve 2 K tiefer“ und „Warmwasser 2 K kälter“ rechnen dann damit statt mit der Außentemperatur; für den Rückblick mit Langzeitstatistik (Zustandsklasse „measurement“). Luft/Wasser: leer lassen.",
    ),
}
SECTIONS = {
    "heating": (
        ("Heating", "Heizen"),
        ("heat_heating", "elec_heating", "aux_heating"),
        (
            "The heat the heat pump produced and the electricity its compressor needed for it: cumulative meters in Wh/kWh/MWh, not power.",
            "Die Wärme, die die Wärmepumpe erzeugt hat, und der Strom, den ihr Kompressor dafür gebraucht hat: fortlaufende Zähler in Wh/kWh/MWh, keine Leistung.",
        ),
    ),
    "dhw": (
        ("Hot water", "Warmwasser"),
        ("heat_dhw", "elec_dhw", "aux_dhw", "dhw_temp"),
        None,
    ),
    "cooling": (("Cooling", "Kühlen"), ("heat_cooling", "elec_cooling"), None),
    "boiler": (
        ("Boiler (hybrid system)", "Kessel (Hybridanlage)"),
        ("boiler_heat_heating", "boiler_heat_dhw", "fuel_heating", "fuel_dhw"),
        (
            "Only with a boiler next to the heat pump (e.g. hybrid manager HM200). Wärmewacht never counts the boiler as heat pump energy: its heat goes into heat load, energy signature and the heat pump's share. Best the heat the boiler reports itself; only without it the fuel (heat = fuel × boiler efficiency, settings).",
            "Nur mit einem Kessel neben der Wärmepumpe (z. B. Hybrid Manager HM200). Wärmewacht zählt den Kessel nie als Wärmepumpe: Seine Wärme geht in Heizlast, Energiesignatur und den Anteil der Wärmepumpe ein. Am besten die Wärme, die der Kessel selbst meldet; nur ohne sie den Brennstoff (Wärme = Brennstoff × Kesselnutzungsgrad, Einstellungen).",
        ),
    ),
    "operation": (
        ("Operation", "Betrieb"),
        ("compressor", "activity", "starts_total"),
        (
            "For starts, short runs, defrosts and standby.",
            "Für Starts, Kurzläufe, Abtauungen und Stillstand.",
        ),
    ),
    "totals": (
        (
            "One meter for all modes, special meters",
            "Ein Zähler für alle Betriebsarten, Sonderzähler",
        ),
        (
            "heat_total",
            "elec_total",
            "aux_total",
            "elec_defrost",
            "elec_standby",
            "runtime_heating",
            "starts_heating",
        ),
        (
            "Only if the heat pump counts heat or electricity not per mode (then leave the fields per mode empty), counts the electricity of defrosts and standby apart (Lambda, iDM), or has a counter of the run time in heating, optionally also of the starts (look-back of the run time per outdoor temperature).",
            "Nur, wenn die Wärmepumpe Wärme oder Strom nicht je Betriebsart zählt (dann die Felder je Betriebsart leer lassen), den Strom fürs Abtauen und den Stillstand getrennt zählt (Lambda, iDM) oder einen Zähler der Laufzeit im Heizbetrieb hat, gern auch der Starts (Rückblick der Laufzeit je Außentemperatur).",
        ),
    ),
    "measurements": (
        ("Measurements", "Messwerte"),
        (
            "outdoor_temp",
            "flow_temp",
            "return_temp",
            "flow_rate",
            "system_pressure",
            "source_temp",
        ),
        None,
    ),
    "activity_parts": (
        ("Activity from several entities", "Betriebsart aus mehreren Entitäten"),
        ("defrost_flag", "dhw_flag", "cooling_flag", "heating_flag", "cooling_mode"),
        (
            "Only if the heat pump has no single activity entity. An 'on' flag wins in this order: defrost, hot water, cooling, heating. The set mode turns heating into cooling while it cools.",
            "Nur, wenn die Wärmepumpe keine einzelne Betriebsart-Entität hat. Ein Merker „an“ gewinnt in dieser Reihenfolge: Abtauen, Warmwasser, Kühlen, Heizen. Die eingestellte Betriebsart macht aus Heizen Kühlen, solange sie kühlt.",
        ),
    ),
}
MONTHS_EN = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
MONTHS_DE = [
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
]


# Fields a template did not find (config_flow.MORE): every field of the form.
MORE = (
    (
        "More fields (not found by the template)",
        "Weitere Felder (von der Vorlage nicht gefunden)",
    ),
    (
        "The template found nothing for these. Fill one in only if you are sure the entity delivers exactly this; one that only sounds alike gives wrong figures. Is something missing here that your integration provides? Feel free to let us know ([issue]({issues_url})), then the template fills it in itself.",
        "Dafür hat die Vorlage nichts gefunden. Nur ausfüllen, wenn du sicher bist, dass die Entität genau das liefert; eine nur ähnlich klingende ergibt falsche Werte. Fehlt hier etwas, das deine Integration liefert? Gib gern Bescheid ([Issue]({issues_url})), dann trägt die Vorlage es künftig selbst ein.",
    ),
)

OPTION_LABELS = {
    "change_from": ("Valid from", "Gültig ab"),
    "change_electricity_price": ("Electricity price", "Strompreis"),
    "change_electricity_base_price": ("Electricity base price", "Strom-Grundpreis"),
    "change_gas_price": ("Gas price", "Gas-Arbeitspreis"),
    "change_gas_base_price": ("Gas base price", "Gas-Grundpreis"),
    "change_oil_price": ("Oil price", "Ölpreis"),
    "remove_change": ("Remove a price change", "Preisänderung entfernen"),
    "min_electricity": (
        "Minimum electricity for a ratio",
        "Mindeststrom für eine Arbeitszahl",
    ),
    "short_run_minutes": ("Short run below", "Kurzlauf unter"),
    "critical_run_minutes": ("Critical run below", "Kritischer Lauf unter"),
    "starts_per_hour": (
        "Conspicuous above starts per hour",
        "Auffällig ab Starts pro Stunde über",
    ),
    "starts_per_day": (
        "Conspicuous above starts per day",
        "Auffällig ab Starts pro Tag über",
    ),
    "starts_now": (
        "Starts total (as of now, e.g. from the heat pump's display)",
        "Starts gesamt (Stand jetzt, z. B. vom Display der Wärmepumpe)",
    ),
    "add_aux_heat": (
        "Add the backup heater's heat",
        "Wärme des Heizstabs dazuzählen",
    ),
    "season_start_month": ("Season starts in", "Saison beginnt im"),
    "analysis_from": ("Evaluation from", "Auswertung ab"),
    "analysis_from_clear": (
        "Remove the date, evaluate everything again",
        "Datum entfernen, wieder alles auswerten",
    ),
    "aux_mild_from": (
        "Backup heater: mild weather from",
        "Heizstab: milde Witterung ab",
    ),
    "efficiency_drop_percent": ("Efficiency dropped from", "Effizienz gesunken ab"),
    "disinfection_temp": ("Thermal disinfection from", "Thermische Desinfektion ab"),
    "electricity_price": ("Electricity price", "Strompreis"),
    "electricity_price_entity": ("Electricity price sensor", "Strompreis-Sensor"),
    "electricity_base_price": ("Electricity base price", "Strom-Grundpreis"),
    "gas_price": ("Gas working price", "Gas-Arbeitspreis"),
    "gas_base_price": ("Gas base price", "Gas-Grundpreis"),
    "oil_price": ("Oil price", "Ölpreis"),
    "comparison_boiler": ("Kind of the old boiler", "Art des alten Kessels"),
    "comparison_efficiency": (
        "Custom efficiency of the old boiler (Hs)",
        "Eigener Nutzungsgrad des alten Kessels (Hs)",
    ),
    "grid_import_entity": (
        "Grid import meter (own PV and battery)",
        "Netzbezug-Zähler (eigene PV und Batterie)",
    ),
    "feed_in_entity": ("Feed-in meter", "Einspeisezähler"),
    "pv_entity": ("PV production meter", "PV-Erzeugungszähler"),
    "battery_charged_entity": ("Battery charge meter", "Batterie-Ladezähler"),
    "battery_discharged_entity": ("Battery discharge meter", "Batterie-Entladezähler"),
    "feed_in_tariff": ("Feed-in tariff", "Einspeisevergütung"),
    "design_outdoor_temp": ("Design outdoor temperature", "Normaußentemperatur"),
    "rated_power_kw": ("Rated heating power at A-7/W35", "Heizleistung bei A−7/W35"),
    "min_power_kw": ("Smallest heating power", "Kleinste Heizleistung"),
    "room_entities": (
        "Rooms (thermostats or thermometers)",
        "Räume (Thermostate oder Thermometer)",
    ),
    "room_target": ("Wish temperature", "Wunschtemperatur"),
    "target_entities": ("Setpoints (optional)", "Sollwerte (optional)"),
    "valve_entities": ("Valve openings (optional)", "Ventilöffnungen (optional)"),
}
OPTION_HELP = {
    "change_electricity_price": (
        "ct/kWh gross (30 for €0.30), grid electricity. With a price sensor: for hours without its price.",
        "ct/kWh brutto (30 für 0,30 €), Netzbezug. Mit Strompreis-Sensor: für Stunden ohne dessen Preis.",
    ),
    "change_electricity_base_price": (
        "€ per year gross, only for a separate heat pump meter.",
        "€ je Jahr brutto, nur bei eigenem Wärmepumpenzähler.",
    ),
    "change_gas_price": (
        "ct/kWh gross (10 for €0.10), gross calorific value.",
        "ct/kWh brutto (10 für 0,10 €), Brennwert.",
    ),
    "change_gas_base_price": ("€ per year gross.", "€ je Jahr brutto."),
    "change_oil_price": (
        "€ per 100 l gross (105 for €1.05 per litre).",
        "€ je 100 l brutto (105 für 1,05 € je Liter).",
    ),
    "remove_change": (
        "Then the prices before apply again.",
        "Danach gelten wieder die Preise davor.",
    ),
    "starts_now": (
        "Only shown without a start counter of the heat pump. Enter the starts the heat pump shows; Wärmewacht counts on from this value. Correct it again any time.",
        "Nur ohne Startzähler der Wärmepumpe. Die Starts eintragen, die die Wärmepumpe anzeigt; Wärmewacht zählt ab diesem Wert weiter. Jederzeit wieder korrigierbar.",
    ),
    "add_aux_heat": (
        "Only if your heat meter does not measure the backup heater, e.g. a heating element in the hot water tank behind the heat meter. Its electricity then counts as heat as well (1 kWh electricity = 1 kWh heat). Leave it off if the heat meter sees the heater, otherwise its heat counts twice. Switching it on or off computes the time before the setup again.",
        "Nur wenn dein Wärmemengenzähler den Heizstab nicht mitmisst, etwa ein Heizstab im Warmwasserspeicher hinter dem Zähler. Sein Strom zählt dann auch als Wärme (1 kWh Strom = 1 kWh Wärme). Misst der Zähler den Heizstab mit, ausgeschaltet lassen, sonst zählt seine Wärme doppelt. Beim Ein- oder Ausschalten rechnet Wärmewacht die Zeit vor der Einrichtung neu.",
    ),
    "starts_per_day": (
        "Optional, e.g. for a heat pump that only switches on and off: more starts within the last 24 hours make cycling conspicuous. Empty: off.",
        "Optional, z. B. für eine Wärmepumpe, die nur ein- und ausschaltet: Mehr Starts in den letzten 24 Stunden machen das Takten auffällig. Leer: aus.",
    ),
    "min_electricity": (
        "Below it the ratio is unknown instead of a random value.",
        "Darunter ist die Arbeitszahl unbekannt statt zufällig.",
    ),
    "season_start_month": (
        "The current season is recomputed from the statistics.",
        "Die laufende Saison wird aus der Statistik neu berechnet.",
    ),
    "analysis_from": (
        "Empty: all days.",
        "Leer: alle Tage.",
    ),
    "aux_mild_from": (
        "Daily mean outdoor temperature from which the heat pump should heat alone.",
        "Tagesmittel der Außentemperatur, ab dem die Wärmepumpe allein heizen sollte.",
    ),
    "efficiency_drop_percent": (
        "Drop of the heating ratio against the previous season at the same outdoor temperature; off again 5 points lower.",
        "Rückgang der AZ Heizen gegenüber der Vorsaison bei gleicher Außentemperatur; aus erst 5 Punkte darunter.",
    ),
    "disinfection_temp": (
        "Hot water temperature from which a charge counts as thermal disinfection (DVGW W 551: 60 °C at the outlet; the storage sensor may read lower).",
        "Warmwasser-Temperatur, ab der eine Ladung als thermische Desinfektion zählt (DVGW W 551: 60 °C am Austritt; der Speicherfühler zeigt oft weniger).",
    ),
    "electricity_price": (
        "Gross price of the heat pump's electricity in cents per kWh, e.g. 30 for €0.30; empty: no costs. With a price sensor (under “More prices”): for the hours without its price.",
        "Bruttopreis für den Strom der Wärmepumpe in Cent je kWh, z. B. 30 für 0,30 €; leer: keine Kosten. Mit Strompreis-Sensor (unter „Weitere Preise“): für die Stunden ohne dessen Preis.",
    ),
    "electricity_price_entity": (
        "For a dynamic tariff (Tibber, Nordpool, EPEX Spot …) or a template: each hour is priced with the sensor's mean of that hour from the long-term statistics (needs state class measurement), also the look-back before the setup. Unit ct/kWh, €/kWh or €/MWh.",
        "Für dynamische Tarife (Tibber, Nordpool, EPEX Spot …) oder ein Template: Jede Stunde wird mit dem Mittel des Sensors in dieser Stunde aus der Langzeitstatistik bewertet (braucht die Zustandsklasse measurement), auch der Rückblick vor der Einrichtung. Einheit ct/kWh, €/kWh oder €/MWh.",
    ),
    "electricity_base_price": (
        "Only for a separate heat pump meter (heat pump tariff), gross per year. On the household meter leave it empty: that base price is paid anyway.",
        "Nur bei eigenem Wärmepumpenzähler (Wärmepumpentarif), brutto je Jahr. Am Haushaltszähler leer lassen: Dessen Grundpreis fällt ohnehin an.",
    ),
    "gas_price": (
        "Gross, in cents per kWh on the gross calorific value (as on the gas bill), e.g. 10 for €0.10. For an old oil boiler enter the oil price instead.",
        "Brutto in Cent je kWh Brennwert (wie auf der Gasrechnung), z. B. 10 für 0,10 €. Bei einer alten Ölheizung stattdessen den Ölpreis eintragen.",
    ),
    "gas_base_price": (
        "Gross per year; spread over the days of a period. Only with the gas price.",
        "Brutto je Jahr; wird auf die Tage eines Zeitraums verteilt. Nur zum Gaspreis.",
    ),
    "oil_price": (
        "Instead of the gas price: compares with an oil boiler. Gross per 100 litres, as the dealer quotes it (e.g. 105 for €1.05 per litre); a litre of heating oil EL counts as 10.66 kWh on the gross calorific value.",
        "Statt des Gaspreises: vergleicht mit einem Ölkessel. Brutto je 100 Liter, wie beim Händler (z. B. 105 für 1,05 € je Liter); ein Liter Heizöl EL zählt 10,66 kWh auf den Brennwert.",
    ),
    "comparison_boiler": (
        'Empty: condensing boiler. An older boiler needs more fuel for the same heat: low temperature boiler (about 1987–1994) 0.79, constant temperature boiler (mostly before 1990) 0.70 on the gross calorific value (DIN V 4701-10, IWU 2005). These are standard values; if you know your boiler\'s, choose "Custom value".',
        "Leer: Brennwertkessel. Ein älterer Kessel braucht für dieselbe Wärme mehr Brennstoff: Niedertemperaturkessel (etwa 1987–1994) 0,79, Konstanttemperaturkessel (meist vor 1990) 0,70 auf den Brennwert (DIN V 4701-10, IWU 2005). Das sind Normwerte; kennst du den deines Kessels, „Eigener Wert“ wählen.",
    ),
    "comparison_efficiency": (
        'Only for "Custom value": the share of the fuel that becomes heat over the year, on the gross calorific value.',
        "Nur für „Eigener Wert“: Anteil des Brennstoffs, der übers Jahr zu Wärme wird, bezogen auf den Brennwert.",
    ),
    "grid_import_entity": (
        "Optional: the meter of the grid connection the heat pump is behind. With it, heat pump electricity from own PV or battery costs the feed-in tariff instead of the grid price (only the costs change, not the performance factors). Not for a separate heat pump tariff meter.",
        "Optional: der Zähler am Netzanschluss, hinter dem die Wärmepumpe hängt. Damit kostet Strom der Wärmepumpe aus eigener PV oder Batterie die Einspeisevergütung statt den Netzpreis (nur die Kosten ändern sich, nicht die Arbeitszahlen). Nicht für einen eigenen Wärmepumpenzähler.",
    ),
    "feed_in_entity": (
        "With feed-in and PV meters the heat pump gets the grid share of the whole house; without them the grid import goes to the heat pump first.",
        "Mit Einspeise- und PV-Zähler bekommt die Wärmepumpe den Netzanteil des ganzen Hauses; ohne sie geht der Netzbezug zuerst an die Wärmepumpe.",
    ),
    "pv_entity": (
        "With a hybrid inverter: its AC output.",
        "Bei einem Hybrid-Wechselrichter: dessen AC-Ausgang.",
    ),
    "battery_charged_entity": (
        "Optional, only together with the discharge meter.",
        "Optional, nur zusammen mit dem Entladezähler.",
    ),
    "feed_in_tariff": (
        "What own electricity would have earned when fed in; empty: 0.",
        "Was eigener Strom bei Einspeisung gebracht hätte; leer: 0.",
    ),
    "design_outdoor_temp": (
        "From DIN/TS 12831-1 for your postcode (e.g. the BWP climate map). Without it the heat load is given per kelvin only.",
        "Aus DIN/TS 12831-1 für deine Postleitzahl (z. B. BWP-Klimakarte). Ohne sie nur die Heizlast je Kelvin.",
    ),
    "rated_power_kw": (
        "From the data sheet; gives the power per heat load.",
        "Aus dem Datenblatt; ergibt die Leistung je Heizlast.",
    ),
    "min_power_kw": (
        "Heat output in kW from the data sheet (e.g. “min. heating capacity A15W35”), "
        "not the electricity drawn; shows whether cycling in mild weather is to be expected.",
        "Wärmeleistung in kW aus dem Datenblatt (z. B. „Min. Heizleistung A15W35“), "
        "nicht der Stromverbrauch; zeigt, ob Takten in der Übergangszeit zu erwarten ist.",
    ),
    "room_entities": (
        "Thermostats or heating groups (climate) and/or room thermometers, one or "
        "more per room. Some also report the valve opening (e.g. Homematic IP "
        "heating groups via the HCU integration, Netatmo valves, Uponor, Versatile "
        "Thermostat with valve regulation); others only whether they heat, then their heating share counts. After OK "
        "you see per room what was found. Assign each entity (or its device) to the "
        "room's area. Whole areas or floors also work: then all thermostats in them "
        "count.",
        "Thermostate bzw. Heizgruppen (climate) und/oder Raumthermometer, je Raum "
        "eines oder mehrere. Manche melden die Ventilöffnung mit (z. B. Heizgruppen "
        "von Homematic IP über die HCU-Integration, Netatmo-Ventile, Uponor, "
        "Versatile Thermostat mit Ventil-Regelung), andere nur, ob sie heizen: Dann zählt ihr Heizanteil. Nach OK "
        "siehst du je Raum, was gefunden wurde. Jede Entität (oder ihr Gerät) dem "
        "Bereich des Raums zuordnen. Ganze Bereiche oder Etagen gehen auch: Dann "
        "zählen alle Thermostate darin.",
    ),
    "room_target": (
        "Empty: the thermostats' setpoints. Set it if a thermostat is turned up on "
        "purpose to keep its valve open, or for rooms with thermometers only.",
        "Leer: die Sollwerte der Thermostate. Eintragen, wenn ein Thermostat absichtlich "
        "hoch steht, damit sein Ventil offen bleibt, oder für Räume nur mit Thermometer.",
    ),
    "target_entities": (
        "Only if your thermostats report the setpoint as an entity of its own "
        "(sensor or number in °C): it counts for the room of its area, before the "
        "thermostat's setpoint. Empty: the thermostats' setpoints or the wish "
        "temperature.",
        "Nur wenn deine Thermostate das Soll als eigene Entität melden (Sensor oder "
        "Zahl in °C): Es zählt für den Raum seines Bereichs, vor dem Soll des "
        "Thermostats. Leer: die Sollwerte der Thermostate bzw. die Wunschtemperatur.",
    ),
    "valve_entities": (
        "Only if the thermostats above do not report it: sensors or numbers with the "
        "valve opening in % (e.g. the valve position of radiator thermostats, "
        "channels of a floor heating controller), Z-Wave “Valve control” (0-99) or "
        "valves (Bosch Smart Home). Some "
        "integrations create them disabled or under diagnostics: enable them first. "
        "They count for the room of their own area: if a controller sits in another "
        "room, give each sensor the area of its room. Choose a device (e.g. the "
        "floor heating controller) or a label to take all its valve channels at "
        "once.",
        "Nur wenn die Thermostate oben sie nicht mitmelden: Sensoren oder Zahlen mit "
        "der Ventilöffnung in % (z. B. Ventilstellung der Heizkörperthermostate, "
        "Kanäle eines Fußbodenheizungs-Controllers), „Valve control“ von Z-Wave (0–99) "
        "oder Ventile (Bosch Smart Home). "
        "Manche Integrationen legen sie deaktiviert oder unter Diagnose an: dann "
        "zuerst aktivieren. Sie zählen für den Raum ihres eigenen Bereichs: Hängt ein "
        "Controller in einem anderen Raum, jedem Sensor den Bereich seines Raums geben. "
        "Wähle ein Gerät (z. B. den Fußbodenheizungs-Controller) oder ein Label, um "
        "alle Ventil-Kanäle darin auf einmal zu nehmen.",
    ),
}

# The options form (config_flow.OPTION_TOP, OPTION_SECTIONS): what nearly
# everyone sets on top, the rest in collapsed sections.
OPTION_TOP = ("electricity_price", "design_outdoor_temp")
OPTION_SECTIONS = {
    "costs": (
        (
            "More prices and comparison with the old boiler (optional)",
            "Weitere Preise und Vergleich mit dem alten Kessel (optional)",
        ),
        (
            "Every field may stay empty. Without an electricity price (fixed above or a sensor) there are no costs; without a gas or oil price no comparison with the old boiler; without a base price only the working prices are compared.",
            "Jedes Feld darf leer bleiben. Ohne Strompreis (fest oben oder als Sensor) gibt es keine Kosten, ohne Gas- oder Ölpreis keinen Vergleich mit dem alten Kessel, ohne Grundpreis nur die Arbeitspreise.",
        ),
        (
            "electricity_price_entity",
            "electricity_base_price",
            "gas_price",
            "gas_base_price",
            "oil_price",
            "comparison_boiler",
            "comparison_efficiency",
        ),
    ),
    "pv": (
        (
            "Own PV and battery in the costs (optional)",
            "Eigene PV und Batterie in den Kosten (optional)",
        ),
        (
            "Only the costs change, not the performance factors: heat pump electricity from own PV or battery costs the feed-in tariff instead of the grid price. The grid import meter switches it on. All meters here are energy meters in kWh (also Wh, MWh), not power: running on or reset every day, with long-term statistics.",
            "Nur die Kosten ändern sich, nicht die Arbeitszahlen: Strom der Wärmepumpe aus eigener PV oder Batterie kostet die Einspeisevergütung statt den Netzpreis. Der Netzbezug-Zähler schaltet das ein. Alle Zähler hier sind Energiezähler in kWh (auch Wh, MWh), keine Leistung: fortlaufend oder täglich zurückgesetzt, mit Langzeitstatistik.",
        ),
        (
            "grid_import_entity",
            "feed_in_entity",
            "pv_entity",
            "battery_charged_entity",
            "battery_discharged_entity",
            "feed_in_tariff",
        ),
    ),
    "price_change": (
        (
            "Price change from a date (optional)",
            "Preisänderung ab einem Datum (optional)",
        ),
        (
            "New prices from midnight of that day; before it the previous ones apply. The prices above apply from the start. Fields left empty stay as they are. Costs and the comparison with the old boiler then use, hour by hour or day by day, the price valid at the time.",
            "Neue Preise ab Mitternacht dieses Tages; davor gelten die bisherigen. Die Preise oben gelten ab Beginn. Leer gelassene Felder bleiben, wie sie sind. Kosten und der Vergleich mit dem alten Kessel rechnen dann jede Stunde bzw. jeden Tag mit dem Preis, der damals galt.",
        ),
        (
            "change_from",
            "change_electricity_price",
            "change_electricity_base_price",
            "change_gas_price",
            "change_gas_base_price",
            "change_oil_price",
            "remove_change",
        ),
    ),
    "heat_load": (
        (
            "Heating power from the data sheet (optional)",
            "Heizleistung laut Datenblatt (optional)",
        ),
        None,
        ("rated_power_kw", "min_power_kw"),
    ),
    "rooms": (
        ("Check the heating curve (optional)", "Heizkurve prüfen (optional)"),
        (
            "Rooms tell whether the heating curve could be lower: a room whose valve "
            "throttles holds its setpoint anyway, the room with the valve open the widest "
            "decides. Rooms are grouped by their Home Assistant area; the summary above "
            "shows which room got what.",
            "Räume zeigen, ob die Heizkurve tiefer könnte: Ein Raum, dessen Ventil drosselt, "
            "hält sein Soll ohnehin; es zählt der Raum mit dem am weitesten offenen Ventil. "
            "Die Räume ergeben sich aus den Bereichen in Home Assistant; die Übersicht oben "
            "zeigt, welcher Raum was bekommen hat.",
        ),
        ("room_entities", "room_target", "target_entities", "valve_entities"),
    ),
    "limits": (
        ("Limits and evaluation", "Grenzen und Auswertung"),
        (
            "When a check counts as conspicuous, and how ratios and seasons are counted. The defaults fit most heat pumps; change them only if a check is too strict or too lax for yours.",
            "Ab wann eine Prüfung auffällig ist und wie Arbeitszahlen und Saisons gezählt werden. Die Vorgaben passen für die meisten Wärmepumpen; nur ändern, wenn eine Prüfung bei deiner zu streng oder zu locker ist.",
        ),
        (
            "min_electricity",
            "short_run_minutes",
            "critical_run_minutes",
            "starts_per_hour",
            "starts_per_day",
            "aux_mild_from",
            "efficiency_drop_percent",
            "disinfection_temp",
            "season_start_month",
            "starts_now",
            "add_aux_heat",
        ),
    ),
    "restart": (
        (
            "Start the evaluation afresh (optional)",
            "Auswertung neu beginnen (optional)",
        ),
        (
            "For example after a new heat pump or a replaced part: the days before this date are left out of the performance curve, heating curve, heat load and findings. Counters, performance factors and costs stay as they are.",
            "Etwa nach dem Einbau einer neuen Wärmepumpe oder dem Tausch eines Bauteils: Die Tage vor diesem Datum lässt Wärmewacht bei Kennlinie, Heizkurve, Heizlast und Befunden weg. Zähler, Arbeitszahlen und Kosten bleiben, wie sie sind.",
        ),
        ("analysis_from", "analysis_from_clear"),
    ),
}


def _options_init(t) -> dict:
    """The options form of a heat pump: fields on top, sections below."""

    def fields(keys: tuple[str, ...]) -> dict:
        part = {"data": {k: t(OPTION_LABELS[k]) for k in keys}}
        if helps := {k: t(OPTION_HELP[k]) for k in keys if k in OPTION_HELP}:
            part["data_description"] = helps
        return part

    sections = {}
    for name, (title, desc, keys) in OPTION_SECTIONS.items():
        sections[name] = {"name": t(title), **fields(keys)}
        if desc:
            sections[name]["description"] = t(desc)
    return {
        "title": t(("Settings", "Einstellungen")),
        **fields(OPTION_TOP),
        "sections": sections,
    }


def _build(lang: int) -> dict:
    t = lambda pair: pair[lang]  # noqa: E731
    sections = {}
    for key, (names, fields, desc) in SECTIONS.items():
        section = {"name": t(names), "data": {f: t(FIELDS[f]) for f in fields}}
        if desc:
            section["description"] = t(desc)
        if help_texts := {f: t(FIELD_HELP[f]) for f in fields if f in FIELD_HELP}:
            section["data_description"] = help_texts
        sections[key] = section
    sections["more"] = {
        "name": t(MORE[0]),
        "description": t(MORE[1]),
        "data": {f: t(FIELDS[f]) for _, fields, _ in SECTIONS.values() for f in fields},
        "data_description": {
            f: t(FIELD_HELP[f])
            for _, fields, _ in SECTIONS.values()
            for f in fields
            if f in FIELD_HELP
        },
    }
    sensors = {}
    for scope, (en, de, _) in SCOPES.items():
        for period, names in PERIODS.items():
            sensors[f"ratio_{scope}_{period}"] = {
                "name": f"{(en, de)[lang]} {t(names)}"
            }
    sensors.update({k: {"name": t(v[:2])} for k, v in SENSORS.items()})
    sensors.update({k: {"name": t(v[:2])} for k, v in HYBRID_SENSORS.items()})
    sensors.update(
        {
            f"{k}_status": {
                "name": t(v[:2]),
                "state": {s: t(names) for s, names in STATUS_STATES.items()},
            }
            for k, v in STATUS.items()
        }
    )
    return {
        "config": {
            "step": {
                "user": {
                    "title": t(("Set up a heat pump", "Wärmepumpe einrichten")),
                    "description": t(
                        (
                            "Wärmewacht only reads existing entities and never controls the heat pump. Templates found {found} heat pump(s); every entity can be changed in the next step.\n\n"
                            "Your heat pump is not listed or something is missing? Set it up by hand and feel free to let us know ([issue]({issues_url}) with the “Report for a bug report”): that is how a template comes about.",
                            "Wärmewacht liest nur vorhandene Entitäten und steuert die Wärmepumpe nie. Vorlagen haben {found} Wärmepumpe(n) gefunden; im nächsten Schritt lässt sich jede Entität ändern.\n\n"
                            "Deine Wärmepumpe ist nicht dabei oder etwas fehlt? Richte sie von Hand ein und gib gern Bescheid ([Issue]({issues_url}) mit dem „Bericht für Fehlermeldung“): Daraus wird eine Vorlage.",
                        )
                    ),
                    "data": {
                        "name": t(("Name", "Name")),
                        "source": t(("Source", "Quelle")),
                    },
                    "data_description": {
                        "name": t(
                            ("Prefix of the entity ids.", "Präfix der Entity-IDs.")
                        ),
                        "source": t(
                            (
                                "A found heat pump fills in the entities; manual: pick them yourself.",
                                "Eine gefundene Wärmepumpe füllt die Entitäten aus; manuell: selbst auswählen.",
                            )
                        ),
                    },
                },
                "entities": {
                    "title": t(("Entities", "Entitäten")),
                    "description": t(
                        (
                            "At least one mode needs a heat and an electricity meter, or at least the compressor (then cycling and electricity only, no ratios). Electricity meters of the compressor without backup heater; the backup heater separately.\n\nFilled in by a template: the sections show what it found, the rest is under “More fields”. Leave a field empty rather than choose something similar; a wrong entity gives wrong figures.",
                            "Mindestens ein Modus braucht einen Wärme- und einen Stromzähler oder wenigstens den Kompressor (dann nur Takte und Strom, keine Arbeitszahlen). Stromzähler des Kompressors ohne Heizstab; den Heizstab getrennt.\n\nVon einer Vorlage ausgefüllt: Die Abschnitte zeigen, was sie gefunden hat, der Rest steht unter „Weitere Felder“. Ein Feld lieber leer lassen als etwas Ähnliches wählen; eine falsche Entität ergibt falsche Werte.",
                        )
                    ),
                    "sections": sections,
                },
            },
            "error": {
                "no_mode": t(
                    (
                        "Choose a heat and an electricity meter for at least one mode, or at least the compressor (then cycling and electricity only, no ratios).",
                        "Für mindestens einen Modus einen Wärme- und einen Stromzähler wählen oder wenigstens den Kompressor (dann nur Takte und Strom, keine Arbeitszahlen).",
                    )
                ),
                "energy_unit": t(
                    (
                        "“{entity}” is not an energy counter in Wh, kWh or MWh "
                        "(unit: {unit}; “–” means none).",
                        "„{entity}“ ist kein Energiezähler in Wh, kWh oder MWh "
                        "(Einheit: {unit}; „–“ heißt: keine).",
                    )
                ),
                "starts_unit": t(
                    (
                        "“{entity}” does not count starts ({unit}). Choose the counter of the "
                        "compressor starts, usually without a unit. Some integrations create it "
                        "disabled: enable it on the device page first.",
                        "„{entity}“ zählt keine Starts ({unit}). Wähle den Zähler der "
                        "Kompressorstarts, meist ohne Einheit. Manche Integrationen legen ihn "
                        "deaktiviert an: dann erst auf der Geräteseite aktivieren.",
                    )
                ),
                "compressor_text": t(
                    (
                        "The compressor reports a text instead of on/off or a number. Choose an entity that is on while it runs or above 0 (speed, frequency, capacity in %); a status text is not enough.",
                        "Der Kompressor meldet einen Text statt an/aus oder einer Zahl. Wähle eine Entität, die beim Lauf an ist oder über 0 liegt (Drehzahl, Frequenz, Leistung in %); ein Status-Text reicht nicht.",
                    )
                ),
                "aux_twice": t(
                    (
                        "Backup heater either per mode or as total, not both.",
                        "Heizstab entweder je Modus oder gesamt, nicht beides.",
                    )
                ),
                "elec_twice": t(
                    (
                        "Compressor electricity either per mode or as total, not both.",
                        "Strom Kompressor entweder je Modus oder gesamt, nicht beides.",
                    )
                ),
                "heat_twice": t(
                    (
                        "Heat either per mode or as one meter for all modes (heat produced total), not both.",
                        "Wärme entweder je Betriebsart oder als ein Zähler für alle (Erzeugte Wärme gesamt), nicht beides.",
                    )
                ),
                "counter_twice": t(
                    (
                        "The same counter is in two fields (e.g. as heat and as electricity). Each counter belongs in exactly one field.",
                        "Derselbe Zähler steht in zwei Feldern (z. B. als Wärme und als Strom). Jeder Zähler gehört in genau ein Feld.",
                    )
                ),
                "lifetime_counter": t(
                    (
                        "An energy meter rose on several days without starting anew: it looks like a total counter. This source delivers day values (energy today); choose those here. If it is a day counter after all, submit again unchanged.",
                        "Ein Energiezähler ist an mehreren Tagen gestiegen, ohne neu zu beginnen: Er sieht nach einem Gesamtzähler aus. Diese Quelle liefert Tageswerte (Energie heute); hier diese wählen. Ist es doch ein Tageszähler, unverändert noch einmal absenden.",
                    )
                ),
                "day_counter": t(
                    (
                        "An energy meter fell back at the same time of day on several days: it looks like a day counter (energy today). Choose lifetime counters (total energy) here. If it is a total counter after all, submit again unchanged.",
                        "Ein Energiezähler ist an mehreren Tagen zur selben Uhrzeit zurückgefallen: Er sieht nach einem Tageszähler aus (Energie heute). Hier Lebenszeit-Zähler (Gesamtenergie) wählen. Ist es doch ein Gesamtzähler, unverändert noch einmal absenden.",
                    )
                ),
                "same_meters": t(
                    (
                        'Note: the entry "{title}" already evaluates the same meter. To change its entities, use ⋮ → Reconfigure there. If you want a second entry all the same, submit again unchanged.',
                        "Hinweis: Der Eintrag „{title}“ wertet denselben Zähler schon aus. Seine Entitäten änderst du dort unter ⋮ → Neu konfigurieren. Willst du trotzdem einen zweiten Eintrag, unverändert noch einmal absenden.",
                    )
                ),
            },
            "abort": {
                "reconfigure_successful": t(
                    (
                        "Entities saved.",
                        "Entitäten gespeichert.",
                    )
                ),
            },
        },
        "options": {
            "error": {
                "battery_both": t(
                    (
                        "Battery: please choose the charge and the discharge meter, or neither.",
                        "Batterie: bitte Lade- und Entladezähler wählen oder keinen.",
                    )
                ),
                "meter_unit": t(
                    (
                        "{entity} is no energy meter in Wh, kWh or MWh.",
                        "{entity} ist kein Energiezähler in Wh, kWh oder MWh.",
                    )
                ),
                "meter_no_statistics": t(
                    (
                        "{entity} has no long-term statistics with a sum (state class “Total” or “Total increasing”), so every hour would count as grid electricity. A helper that combines several sensors has the state class “Measurement”; a sensor group with the state class set works.",
                        "{entity} hat keine Langzeitstatistik mit Summe (Zustandsklasse „Summenwert“ oder „Steigender Summenwert“), dann zählt jede Stunde als Netzstrom. Der Helfer „Kombinieren der Zustände mehrerer Sensoren“ hat die Zustandsklasse „Messwert“; eine Sensor-Gruppe mit eingestellter Zustandsklasse geht.",
                    )
                ),
                "analysis_from_future": t(
                    (
                        "“Evaluation from” lies in the future.",
                        "„Auswertung ab“ liegt in der Zukunft.",
                    )
                ),
                "valve_unit": t(
                    (
                        "Valve openings must be in %: {entity} has the unit {unit}.",
                        "Ventilöffnungen müssen in % sein: {entity} hat die Einheit {unit}.",
                    )
                ),
                "price_unit": t(
                    (
                        "{entity} reports its price in “{unit}”. Possible are {units}.",
                        "{entity} meldet seinen Preis in „{unit}“. Möglich sind {units}.",
                    )
                ),
                "change_from_required": t(
                    (
                        "Price change: please enter “Valid from”.",
                        "Preisänderung: Bitte „Gültig ab“ angeben.",
                    )
                ),
                "change_empty": t(
                    (
                        "Price change: enter at least one new price.",
                        "Preisänderung: Mindestens einen neuen Preis eintragen.",
                    )
                ),
                "change_exists": t(
                    (
                        "Price change: there is already one for this date. Remove it first, then enter it again.",
                        "Preisänderung: Für dieses Datum gibt es schon eine. Erst entfernen, dann neu eintragen.",
                    )
                ),
                "gas_and_oil": t(
                    (
                        "The comparison is with one old boiler: enter either a gas or an oil price, also in the price changes.",
                        "Verglichen wird mit einem alten Kessel: entweder einen Gas- oder einen Ölpreis eintragen, auch bei den Preisänderungen.",
                    )
                ),
                "electricity_price_unit": t(
                    (
                        "Electricity price {value} ct/kWh, that is €{euro} per kWh? The field takes cents per kWh: for €0.30 enter 30. If the price is right after all, save again unchanged.",
                        "Strompreis {value} ct/kWh, also {euro} € je kWh? Das Feld erwartet Cent je kWh: für 0,30 € also 30 eintragen. Stimmt der Preis doch, unverändert noch einmal speichern.",
                    )
                ),
                "gas_price_unit": t(
                    (
                        "Gas price {value} ct/kWh, that is €{euro} per kWh? The field takes cents per kWh: for €0.10 enter 10. If the price is right after all, save again unchanged.",
                        "Gaspreis {value} ct/kWh, also {euro} € je kWh? Das Feld erwartet Cent je kWh: für 0,10 € also 10 eintragen. Stimmt der Preis doch, unverändert noch einmal speichern.",
                    )
                ),
                "oil_price_unit": t(
                    (
                        "Oil price €{value} per 100 litres, that is €{euro} per litre? The field takes the price of 100 litres: for €1.05 per litre enter 105. If the price is right after all, save again unchanged.",
                        "Ölpreis {value} € je 100 Liter, also {euro} € je Liter? Das Feld erwartet den Preis für 100 Liter: für 1,05 € je Liter also 105 eintragen. Stimmt der Preis doch, unverändert noch einmal speichern.",
                    )
                ),
            },
            "step": {
                "init": _options_init(t),
            },
        },
        "selector": {
            "source": {"options": {"manual": t(("Manual", "Manuell"))}},
            "curve_scope": {
                "options": {
                    "heating": t(("Heating", "Heizen")),
                    "heating_dhw": t(
                        ("Heating and hot water", "Heizen und Warmwasser")
                    ),
                }
            },
            "month": {
                "options": {
                    str(i + 1): (MONTHS_EN, MONTHS_DE)[lang][i] for i in range(12)
                }
            },
            "comparison_boiler": {
                "options": {k: v[lang] for k, v in BOILER_TYPE_OPTIONS.items()}
            },
        },
        "entity": {
            "binary_sensor": {k: {"name": t(v[:2])} for k, v in BINARY.items()},
            "button": {k: {"name": t(v[:2])} for k, v in BUTTONS.items()},
            "sensor": sensors,
        },
        "exceptions": {
            "heat_missing": {
                "message": t(
                    (
                        "Heating plus hot water needs the heat of both: a mode "
                        "has an electricity meter but no heat meter.",
                        "Heizen+WW braucht die Wärme von beiden: Eine Betriebsart "
                        "hat einen Strom-, aber keinen Wärmezähler.",
                    )
                )
            },
            "start_after_end": {
                "message": t(
                    (
                        "The start must be before the end.",
                        "Der Beginn muss vor dem Ende liegen.",
                    )
                )
            },
            "no_outdoor": {
                "message": t(
                    (
                        "This needs an outdoor temperature in the entities.",
                        "Dafür braucht es eine Außentemperatur bei den Entitäten.",
                    )
                )
            },
            "no_recorder": {
                "message": t(
                    (
                        "The report needs the recorder (long-term statistics).",
                        "Der Bericht braucht den Recorder (Langzeitstatistik).",
                    )
                )
            },
            "no_look_back": {
                "message": t(
                    (
                        "This source has no usable statistics for a look-back.",
                        "Diese Quelle hat keine brauchbare Statistik für einen Rückblick.",
                    )
                )
            },
            "look_back_failed": {
                "message": t(
                    (
                        "Reading the statistics failed; see the log.",
                        "Die Statistik ließ sich nicht lesen; Details im Protokoll.",
                    )
                )
            },
        },
        "issues": {
            "missing_entity": {
                "title": t(("Wärmewacht: entity missing", "Wärmewacht: Entität fehlt")),
                "description": t(
                    (
                        "The heat pump {name} uses entities that no longer exist: {entities}. Renamed or removed? Choose them again under Devices & services → Wärmewacht → Reconfigure.",
                        "Die Wärmepumpe {name} nutzt Entitäten, die es nicht mehr gibt: {entities}. Umbenannt oder entfernt? Unter Geräte & Dienste → Wärmewacht → Neu konfigurieren wieder auswählen.",
                    )
                ),
            },
            "energy_unit": {
                "title": t(
                    ("Wärmewacht: unusable unit", "Wärmewacht: unbrauchbare Einheit")
                ),
                "description": t(
                    (
                        "These energy meters of {name} report no unit Wh, kWh or MWh and are not counted: {entities}.",
                        "Diese Energiezähler von {name} melden nicht die Einheit Wh, kWh oder MWh und werden nicht gezählt: {entities}.",
                    )
                ),
            },
            "flow_implausible": {
                "title": t(
                    (
                        "Wärmewacht: flow rate implausible",
                        "Wärmewacht: Durchfluss unplausibel",
                    )
                ),
                "description": t(
                    (
                        "While heating yesterday, {entities} of {name} showed {measured} l/h on average; heat and spread give about {expected} l/h. Usually the unit is wrong (e.g. l/h reported as L/min) or it is the wrong sensor. Check the entity or choose another one under Devices & services → Wärmewacht → Reconfigure. The notice disappears after a day with a fitting flow rate.",
                        "Beim Heizen zeigte {entities} von {name} gestern im Mittel {measured} l/h; Wärme und Spreizung ergeben etwa {expected} l/h. Meist stimmt die Einheit nicht (etwa l/h als L/min gemeldet) oder es ist der falsche Sensor. Prüfe die Entität oder wähle unter Geräte & Dienste → Wärmewacht → Neu konfigurieren eine andere. Der Hinweis verschwindet nach einem Tag mit passendem Durchfluss.",
                    )
                ),
            },
            "flow_zero": {
                "title": t(
                    (
                        "Wärmewacht: flow rate 0 while heating",
                        "Wärmewacht: Durchfluss 0 beim Heizen",
                    )
                ),
                "description": t(
                    (
                        "The flow rate of {name} ({entities}) stood at 0 for {minutes} minutes while the compressor was heating. A heat pump cannot heat without flow; usually the sensor delivers no real value. Check the entity or remove it under Reconfigure. The notice disappears as soon as flow returns.",
                        "Der Durchfluss von {name} ({entities}) stand {minutes} Minuten auf 0, während der Kompressor heizte. Ohne Durchfluss kann eine Wärmepumpe nicht heizen; meist liefert der Sensor keinen echten Wert. Prüfe die Entität oder entferne sie unter Neu konfigurieren. Der Hinweis verschwindet, sobald wieder Durchfluss kommt.",
                    )
                ),
            },
            "lifetime_counter": {
                "title": t(
                    (
                        "Wärmewacht: total counter instead of day values",
                        "Wärmewacht: Gesamtzähler statt Tageswert",
                    )
                ),
                "description": t(
                    (
                        "These energy meters of {name} rose on several of the last days without starting anew, like a total counter: {entities}. This source books day values (energy today); a total counter is counted with its whole value or not at all. Choose the matching day value under Reconfigure. If it is a day counter after all, ignore this notice.",
                        "Diese Energiezähler von {name} sind an mehreren der letzten Tage gestiegen, ohne neu zu beginnen, wie ein Gesamtzähler: {entities}. Diese Quelle bucht Tageswerte (Energie heute); einen Gesamtzähler zählt Wärmewacht mit seinem ganzen Wert oder gar nicht. Unter Neu konfigurieren den passenden Tageswert wählen. Ist es doch ein Tageszähler, den Hinweis ignorieren.",
                    )
                ),
            },
            "day_counter": {
                "title": t(
                    (
                        "Wärmewacht: day counter instead of total",
                        "Wärmewacht: Tageszähler statt Gesamtzähler",
                    )
                ),
                "description": t(
                    (
                        "These energy meters of {name} fell back at the same time of day on several days, like a day counter (energy today): {entities}. Wärmewacht counts them as lifetime counters and misses energy, on days below 1 kWh all of it. Choose the matching total counter under Reconfigure. If it is a total counter after all, ignore this notice.",
                        "Diese Energiezähler von {name} sind an mehreren Tagen zur selben Uhrzeit zurückgefallen, wie ein Tageszähler (Energie heute): {entities}. Wärmewacht zählt sie als Lebenszeit-Zähler und verpasst Energie, an Tagen unter 1 kWh die ganze. Unter Neu konfigurieren den passenden Gesamtzähler wählen. Ist es doch ein Gesamtzähler, den Hinweis ignorieren.",
                    )
                ),
            },
            "energy_stale": {
                "title": t(
                    (
                        "Wärmewacht: no new energy values",
                        "Wärmewacht: keine neuen Energiewerte",
                    )
                ),
                "description": t(
                    (
                        "For more than 30 hours the source of {name} has written no new hourly energy values ({entities}). With myVAILLANT (mypyllant) the energy is fetched only once at load unless the option 'Seconds between energy data updates' is set: set it to 3600 to 7200 seconds, or update one of its energy sensors with an automation. Wärmewacht catches up on the missing hours as soon as they arrive.",
                        "Seit mehr als 30 Stunden hat die Quelle von {name} keine neuen Stundenwerte der Energie geschrieben ({entities}). Bei myVAILLANT (mypyllant) wird die Energie nur einmal beim Laden abgerufen, wenn die Option „Seconds between energy data updates“ nicht gesetzt ist: Stelle sie auf 3600 bis 7200 Sekunden oder aktualisiere einen ihrer Energie-Sensoren per Automation. Wärmewacht holt die fehlenden Stunden nach, sobald sie da sind.",
                    )
                ),
            },
            "source_changed": {
                "title": t(
                    (
                        "Wärmewacht: energy entities changed meaning",
                        "Wärmewacht: Energie-Entitäten haben ihre Bedeutung geändert",
                    )
                ),
                "description": t(
                    (
                        "At least one energy entity of {name} no longer measures what it was chosen for ({entities}); with myVAILLANT this happens when the cloud reorders its energy series, for example after cooling was enabled. Wärmewacht books nothing until the entities are chosen again under Devices & services → Wärmewacht → Reconfigure.",
                        "Mindestens eine Energie-Entität von {name} misst nicht mehr, wofür sie gewählt wurde ({entities}). Bei myVAILLANT geschieht das, wenn die Cloud ihre Energiereihen neu ordnet, etwa nach dem Freischalten von Kühlen. Wärmewacht bucht nichts, bis die Entitäten unter Geräte & Dienste → Wärmewacht → Neu konfigurieren erneut gewählt sind.",
                    )
                ),
            },
            "activity_foreign": {
                "title": t(
                    (
                        "Wärmewacht: activity entity without an activity",
                        "Wärmewacht: Betriebsart-Entität ohne Betriebsart",
                    )
                ),
                "description": t(
                    (
                        "{entities} of {name} reports values that carry no activity on this device (for ViCare E3 controllers 'ready' / 'not_ready'). Defrosts and the mode of runs stay empty. Remove the entity under Devices & services → Wärmewacht → Reconfigure.",
                        "{entities} von {name} meldet Werte, die bei diesem Gerät keine Betriebsart tragen (bei ViCare-E3-Reglern „ready“ / „not_ready“). Abtauungen und die Betriebsart der Läufe bleiben leer. Entferne die Entität unter Geräte & Dienste → Wärmewacht → Neu konfigurieren.",
                    )
                ),
            },
            "compressor_text": {
                "title": t(
                    (
                        "Wärmewacht: compressor without a usable value",
                        "Wärmewacht: Kompressor ohne auswertbaren Wert",
                    )
                ),
                "description": t(
                    (
                        '{entities} of {name} reports "{value}". As compressor Wärmewacht needs on/off or a number that is above 0 while it runs (speed, frequency, capacity in %); until then no runs are counted. Choose a fitting entity under Devices & services → Wärmewacht → Reconfigure.',
                        "{entities} von {name} meldet „{value}“. Als Kompressor braucht Wärmewacht an/aus oder eine Zahl, die beim Lauf über 0 liegt (Drehzahl, Frequenz, Leistung in %); bis dahin zählt Wärmewacht keine Läufe. Wähle unter Geräte & Dienste → Wärmewacht → Neu konfigurieren eine passende Entität.",
                    )
                ),
            },
            "flow_return_swapped": {
                "title": t(
                    (
                        "Wärmewacht: flow and return swapped?",
                        "Wärmewacht: Vor- und Rücklauf vertauscht?",
                    )
                ),
                "description": t(
                    (
                        "While heating yesterday, the flow of {name} was {spread} K colder than the return on average: {entities}. A heat pump warms the water, so the flow must be warmer. Usually the two entities are swapped in Wärmewacht (Devices & services → Wärmewacht → Reconfigure) or the sensors at the heat pump. A flow sensor behind a mixing valve can also cause this. Spread and flow temperature are wrong until then. The notice disappears after a day with a normal spread.",
                        "Beim Heizen war gestern der Vorlauf von {name} im Mittel {spread} K kälter als der Rücklauf: {entities}. Eine Wärmepumpe erwärmt das Wasser, der Vorlauf muss also wärmer sein. Meist sind die beiden Entitäten in Wärmewacht vertauscht (Geräte & Dienste → Wärmewacht → Neu konfigurieren) oder die Fühler an der Wärmepumpe. Auch ein Vorlauffühler hinter einem Mischer kann das bewirken. Spreizung und Vorlauftemperatur stimmen bis dahin nicht. Der Hinweis verschwindet nach einem Tag mit normaler Spreizung.",
                    )
                ),
            },
            "counter_stuck": {
                "title": t(
                    ("Wärmewacht: meter stands still", "Wärmewacht: Zähler steht still")
                ),
                "description": t(
                    (
                        "At {name} the compressor ran for {hours} hours, but these meters did not rise: {entities}. Wärmewacht books nothing meanwhile. Check whether the source (e.g. EMS-ESP) still sends values and whether the entity is enabled. If it is the wrong meter, choose another under Devices & services → Wärmewacht → Reconfigure. The notice disappears as soon as the meter rises again.",
                        "Bei {name} lief der Kompressor {hours} Stunden, aber diese Zähler sind nicht gestiegen: {entities}. Wärmewacht kann in dieser Zeit nichts buchen. Prüfe, ob die Quelle (etwa EMS-ESP) noch Werte schickt und ob die Entität aktiviert ist. Ist es der falsche Zähler, wähle unter Geräte & Dienste → Wärmewacht → Neu konfigurieren einen anderen. Der Hinweis verschwindet, sobald der Zähler wieder steigt.",
                    )
                ),
            },
            "source_unavailable": {
                "title": t(
                    (
                        "Wärmewacht: source unreachable",
                        "Wärmewacht: Quelle nicht erreichbar",
                    )
                ),
                "description": t(
                    (
                        "These entities of {name} have been unavailable for more than {minutes} minutes: {entities}. Meanwhile Wärmewacht lacks values. Check the source (e.g. EMS-ESP, MQTT or Bosch HomeCom). The notice disappears as soon as values arrive again.",
                        "Diese Entitäten von {name} sind seit mehr als {minutes} Minuten nicht verfügbar: {entities}. Solange fehlen Wärmewacht Werte. Prüfe die Quelle (etwa EMS-ESP, MQTT oder Bosch HomeCom). Der Hinweis verschwindet, sobald wieder Werte kommen.",
                    )
                ),
            },
            "outdoor_temp_stuck": {
                "title": t(
                    (
                        "Wärmewacht: outdoor temperature unusable",
                        "Wärmewacht: Außentemperatur unbrauchbar",
                    )
                ),
                "description": t(
                    (
                        "The outdoor temperature of {name} ({entities}) has not changed for {hours} hours. Performance curve, heat load and the checks 'Efficiency dropped' and 'Backup heater on mild days' depend on it. Check the sensor or choose another entity under Reconfigure.",
                        "Die Außentemperatur von {name} ({entities}) hat sich seit {hours} Stunden nicht verändert. Kennlinie, Heizlast und die Prüfungen „Effizienz gesunken“ und „Heizstab bei milder Witterung“ hängen an ihr. Prüfe den Fühler oder wähle unter Neu konfigurieren eine andere Entität.",
                    )
                ),
            },
            "outdoor_temp_implausible": {
                "title": t(
                    (
                        "Wärmewacht: outdoor temperature unusable",
                        "Wärmewacht: Außentemperatur unbrauchbar",
                    )
                ),
                "description": t(
                    (
                        "The outdoor temperature of {name} ({entities}) was outside -35 to +45 °C for {hours} hours yesterday. Performance curve, heat load and the checks 'Efficiency dropped' and 'Backup heater on mild days' depend on it. Check the sensor or choose another entity under Reconfigure.",
                        "Die Außentemperatur von {name} ({entities}) lag gestern {hours} Stunden außerhalb von −35 bis +45 °C. Kennlinie, Heizlast und die Prüfungen „Effizienz gesunken“ und „Heizstab bei milder Witterung“ hängen an ihr. Prüfe den Fühler oder wähle unter Neu konfigurieren eine andere Entität.",
                    )
                ),
            },
        },
        "services": {
            "report": {
                "name": t(("Report", "Bericht")),
                "description": t(
                    (
                        "Heat, electricity and ratios of a period, also before the setup (from the long-term statistics), with months.",
                        "Wärme, Strom und Arbeitszahlen eines Zeitraums, auch vor der Einrichtung (aus der Langzeitstatistik), mit Monaten.",
                    )
                ),
                "fields": {
                    "config_entry": {
                        "name": t(("Heat pump", "Wärmepumpe")),
                        "description": t(
                            ("The Wärmewacht entry.", "Der Wärmewacht-Eintrag.")
                        ),
                    },
                    "start": {
                        "name": t(("Start", "Beginn")),
                        "description": t(
                            (
                                "Without: start of the current season. Times without zone are local time.",
                                "Ohne: Beginn der laufenden Saison. Zeiten ohne Zone sind Ortszeit.",
                            )
                        ),
                    },
                    "end": {
                        "name": t(("End", "Ende")),
                        "description": t(("Without: now.", "Ohne: jetzt.")),
                    },
                },
            },
            "performance_curve": {
                "name": t(("Performance curve", "AZ-Kennlinie")),
                "description": t(
                    (
                        "Ratio per 2-K class of the daily mean outdoor temperature, without standby (at least 7 days per class).",
                        "Arbeitszahl je 2-K-Klasse der Tagesmitteltemperatur, ohne Stillstand (mindestens 7 Tage je Klasse).",
                    )
                ),
                "fields": {
                    "config_entry": {
                        "name": t(("Heat pump", "Wärmepumpe")),
                        "description": t(
                            ("The Wärmewacht entry.", "Der Wärmewacht-Eintrag.")
                        ),
                    },
                    "start": {
                        "name": t(("Start", "Beginn")),
                        "description": t(
                            (
                                "Without: start of the current season. Do not mix seasons with different heating curves.",
                                "Ohne: Beginn der laufenden Saison. Saisons mit verschiedener Heizkurve nicht mischen.",
                            )
                        ),
                    },
                    "end": {
                        "name": t(("End", "Ende")),
                        "description": t(("Without: now.", "Ohne: jetzt.")),
                    },
                    "scope": {
                        "name": t(("Scope", "Umfang")),
                        "description": t(
                            (
                                "Heating, or heating and hot water.",
                                "Heizen oder Heizen und Warmwasser.",
                            )
                        ),
                    },
                },
            },
            "heat_load": {
                "name": t(("Heat load", "Heizlast")),
                "description": t(
                    (
                        "Energy signature: weekly heating power over the weekly mean outdoor temperature (weeks below 12 °C).",
                        "Energiesignatur: Wochenmittel der Heizleistung über dem Wochenmittel der Außentemperatur (Wochen unter 12 °C).",
                    )
                ),
                "fields": {
                    "config_entry": {
                        "name": t(("Heat pump", "Wärmepumpe")),
                        "description": t(
                            ("The Wärmewacht entry.", "Der Wärmewacht-Eintrag.")
                        ),
                    },
                    "start": {
                        "name": t(("Start", "Beginn")),
                        "description": t(
                            (
                                "Without: the window of the heat load sensors (the last complete season, without a usable one the current season so far).",
                                "Ohne: der Zeitraum der Heizlast-Sensoren (die letzte vollständige Saison, ohne verwertbare die laufende bis jetzt).",
                            )
                        ),
                    },
                    "end": {
                        "name": t(("End", "Ende")),
                        "description": t(
                            (
                                "Without: end of that window, or now with a start.",
                                "Ohne: Ende dieses Zeitraums, mit Beginn: jetzt.",
                            )
                        ),
                    },
                    "design_outdoor_temp": {
                        "name": t(
                            ("Design outdoor temperature", "Normaußentemperatur")
                        ),
                        "description": t(
                            (
                                "Without: the one from the settings.",
                                "Ohne: die aus den Einstellungen.",
                            )
                        ),
                    },
                },
            },
        },
    }


DISABLED_HINT = (
    "Disabled entities a template would use: {disabled}. Enable them in the entity settings, wait until they report a value, then start this setup again.",
    "Deaktivierte Entitäten, die eine Vorlage nutzen würde: {disabled}. In den Entitäts-Einstellungen aktivieren, warten, bis sie einen Wert melden, dann diese Einrichtung neu starten.",
)


# Gas boiler entry (config_flow.async_step_gas, options, actions).
GAS_STEP = {
    "title": ("Set up a gas boiler", "Gasheizung einrichten"),
    "description": (
        'Before switching to a heat pump: heat load, heating limit and hot water share from the gas consumption of the last 365 days. Wärmewacht reads the long-term statistics of the counters, so a counter with a long history gives results at once. Choose either a total counter (heating and hot water) or a heating counter. No counter in Home Assistant? Choose "Readings by hand" and enter the meter reading now and then, weekly is best.',
        "Vor dem Umstieg auf eine Wärmepumpe: Heizlast, Heizgrenze und Warmwasseranteil aus dem Gasverbrauch der letzten 365 Tage. Wärmewacht liest die Langzeitstatistik der Zähler; ein Zähler mit langer Statistik liefert sofort Ergebnisse. Wähle entweder einen Gesamtzähler (Heizen und Warmwasser) oder einen Zähler nur fürs Heizen. Kein Zähler in Home Assistant? Wähle „Ablesung von Hand“ und trag den Zählerstand ab und zu ein, am besten wöchentlich.",
    ),
}
GAS_FIELDS = {
    "gas_total": (
        "Gas total (heating and hot water)",
        "Gas gesamt (Heizen und Warmwasser)",
    ),
    "gas_heating": ("Gas heating only", "Gas nur Heizen"),
    "gas_dhw": ("Gas hot water", "Gas Warmwasser"),
    "outdoor_temp": ("Outdoor temperature", "Außentemperatur"),
    "flow_temp": ("Flow temperature", "Vorlauftemperatur"),
    "flow_in_circuit": (
        "Flow sensor sits in the heating circuit (after buffer or mixing valve)",
        "Vorlauffühler sitzt im Heizkreis (hinter Puffer oder Mischer)",
    ),
    "manual_unit": ("Readings by hand", "Ablesung von Hand"),
    "calorific_value": ("Calorific value", "Brennwert"),
    "z_number": ("Z-number", "Zustandszahl"),
}
GAS_FIELD_HELP = {
    "gas_total": (
        "A gas meter (pulse, AI-on-the-edge) or the boiler's counter, in kWh or m³, with statistics. Hot water is estimated from summer days unless you choose a hot water counter.",
        "Ein Gaszähler (Impuls, AI-on-the-edge) oder der Zähler der Therme, in kWh oder m³, mit Langzeitstatistik. Warmwasser schätzt Wärmewacht aus Sommertagen, wenn du keinen Warmwasser-Zähler wählst.",
    ),
    "gas_heating": (
        'Only if the boiler counts heating and hot water apart (e.g. Viessmann ViCare); then add the hot water counter as well. Leave "Gas total" empty.',
        "Nur wenn die Therme Heizen und Warmwasser getrennt zählt (z. B. Viessmann ViCare); dann auch den Warmwasser-Zähler eintragen. „Gas gesamt“ bleibt leer.",
    ),
    "gas_dhw": (
        "Optional: gas for hot water, if counted apart.",
        "Optional: Gas für Warmwasser, wenn getrennt gezählt.",
    ),
    "outdoor_temp": (
        "With long-term statistics (state class measurement). A nearby weather station is fine.",
        "Mit Langzeitstatistik (Zustandsklasse measurement). Eine nahe Wetterstation ist in Ordnung.",
    ),
    "flow_temp": (
        "Optional: the flow temperature of the boiler or the heating circuit, with long-term statistics (state class measurement). Gives the flow at 0 °C and at the design temperature – what a heat pump would have to deliver at most. Only with a hot water counter, or with a heating counter if the boiler makes no hot water: a hot water charge lifts the flow. A sensor in the heating circuit needs neither (box below).",
        "Optional: Vorlauftemperatur der Therme oder des Heizkreises, mit Langzeitstatistik (Zustandsklasse measurement). Ergibt den Vorlauf bei 0 °C und bei Normaußentemperatur – höchstens so viel müsste eine Wärmepumpe liefern. Nur mit Warmwasser-Zähler oder mit Heizen-Zähler, wenn die Therme kein Warmwasser macht: Eine Warmwasserladung hebt den Vorlauf. Ein Fühler im Heizkreis braucht beides nicht (Haken darunter).",
    ),
    "flow_in_circuit": (
        "Tick it when the sensor measures the flow of the heating circuit, not the boiler outlet (e.g. after a buffer tank or a mixing valve). Then hot water charges do not affect it, and the flow needs no hot water counter: Wärmewacht takes the hours in which the circuit runs (flow at least 25 °C, days below 15 °C), not the burner hours.",
        "Anhaken, wenn der Fühler den Vorlauf des Heizkreises misst, nicht den Kesselaustritt (z. B. hinter Pufferspeicher oder Mischer). Dann heben ihn Warmwasserladungen nicht, und der Vorlauf braucht keinen Warmwasser-Zähler: Wärmewacht nimmt die Stunden, in denen der Heizkreis läuft (Vorlauf ab 25 °C, Tage unter 15 °C), nicht die Brennerstunden.",
    ),
    "manual_unit": (
        'Instead of a counter: the unit of your gas meter. You enter its reading with the entity "Enter meter reading" or the action "Add meter reading (gas, oil)" (also for older readings, e.g. from bills). Each period between two readings of 5 to 35 days is one point of the energy signature.',
        "Statt eines Zählers: die Einheit deines Gaszählers. Den Stand trägst du über die Entität „Zählerstand eintragen“ oder die Aktion „Zählerstand eintragen (Gas, Öl)“ ein (auch ältere Stände, z. B. aus Rechnungen). Jeder Zeitraum zwischen zwei Ablesungen von 5 bis 35 Tagen ist ein Punkt der Energiesignatur.",
    ),
    "calorific_value": (
        "Only for counters in m³: from the gas bill (kWh per m³, gross calorific value Hs).",
        "Nur für Zähler in m³: aus der Gasrechnung (kWh je m³, Brennwert Hs).",
    ),
    "z_number": (
        "Only for counters in m³: from the gas bill (Zustandszahl).",
        "Nur für Zähler in m³: aus der Gasrechnung.",
    ),
}
GAS_ERRORS = {
    "gas_none": (
        "Choose a gas counter (total, or heating) or readings by hand.",
        "Wähle einen Gaszähler (gesamt oder nur Heizen) oder die Ablesung von Hand.",
    ),
    "gas_manual_and_counter": (
        "Readings by hand need no counter and no flow temperature: leave those empty.",
        "Die Ablesung von Hand braucht keinen Zähler und keine Vorlauftemperatur: Lass diese Felder leer.",
    ),
    "gas_twice": (
        'Either "Gas total" or "Gas heating only", not both.',
        "Entweder „Gas gesamt“ oder „Gas nur Heizen“, nicht beides.",
    ),
    "gas_unit": (
        "A gas counter has no unit Wh, kWh, MWh or m³.",
        "Ein Gaszähler hat keine Einheit Wh, kWh, MWh oder m³.",
    ),
    "gas_no_statistics": (
        "A gas counter has no long-term statistics (state class total or total_increasing).",
        "Ein Gaszähler hat keine Langzeitstatistik (Zustandsklasse total oder total_increasing).",
    ),
    "gas_calorific_value": (
        "Counters in m³ need the calorific value and the Z-number from the gas bill.",
        "Zähler in m³ brauchen Brennwert und Zustandszahl aus der Gasrechnung.",
    ),
    "gas_flow_no_statistics": (
        "The flow temperature has no long-term statistics (state class measurement).",
        "Die Vorlauftemperatur hat keine Langzeitstatistik (Zustandsklasse measurement).",
    ),
}
GAS_OPTIONS = {
    "boiler_efficiency": (
        ("Boiler efficiency (Hs)", "Nutzungsgrad des Kessels (Hs)"),
        (
            "Share of the gas that becomes heat, on the gross calorific value. 0.87 is the field value of condensing boilers (Jagnow/Wolff); older boilers are lower. The heat load changes in proportion.",
            "Anteil des Gases, der zu Wärme wird, bezogen auf den Brennwert. 0,87 ist der Feldwert von Brennwertkesseln (Jagnow/Wolff); ältere Kessel liegen darunter. Die Heizlast ändert sich im selben Verhältnis.",
        ),
    ),
    "design_outdoor_temp": (
        ("Design outdoor temperature", "Normaußentemperatur"),
        (
            "From DIN/TS 12831-1 for your postcode (e.g. the BWP climate map). Without it the heat load is given per kelvin only.",
            "Aus DIN/TS 12831-1 für deine Postleitzahl (z. B. BWP-Klimakarte). Ohne sie nur die Heizlast je Kelvin.",
        ),
    ),
    "gas_price": (
        ("Gas working price", "Gas-Arbeitspreis"),
        (
            "Gross, in cents per kWh on the gross calorific value (as on the gas bill), e.g. 10 for €0.10.",
            "Brutto in Cent je kWh auf den Brennwert (wie auf der Gasrechnung), z. B. 10 für 0,10 €.",
        ),
    ),
    "gas_base_price": (
        ("Gas base price", "Gas-Grundpreis"),
        ("Gross per year.", "Brutto je Jahr."),
    ),
    "calorific_value": (
        ("Calorific value", "Brennwert"),
        (
            "Only for counters in m³: from the gas bill.",
            "Nur für Zähler in m³: aus der Gasrechnung.",
        ),
    ),
    "z_number": (
        ("Z-number", "Zustandszahl"),
        (
            "Only for counters in m³: from the gas bill.",
            "Nur für Zähler in m³: aus der Gasrechnung.",
        ),
    ),
}
GAS_SOURCE = ("Gas boiler (before switching)", "Gasheizung (vor dem Umstieg)")
MANUAL_UNIT_OPTIONS = {
    "m3": ("Meter in m³", "Zähler in m³"),
    "kwh": ("Meter in kWh", "Zähler in kWh"),
}
GAS_READING = ("Enter meter reading", "Zählerstand eintragen")
READING_EXCEPTIONS = {
    "reading_not_rising": (
        "The reading {value} does not fit: a meter only counts up, so it must lie between the readings before and after it.",
        "Der Zählerstand {value} passt nicht: Ein Zähler zählt nur aufwärts, der Stand muss zwischen dem davor und dem danach liegen.",
    ),
    "reading_negative": (
        "A meter reading cannot be negative.",
        "Ein Zählerstand kann nicht negativ sein.",
    ),
    "reading_in_future": (
        "The time of the reading lies in the future.",
        "Der Zeitpunkt der Ablesung liegt in der Zukunft.",
    ),
    "reading_not_found": (
        "There is no reading at this time (to the minute).",
        "Zu diesem Zeitpunkt (auf die Minute) gibt es keinen Zählerstand.",
    ),
    "not_manual_gas": (
        "This entry is not a gas or oil boiler with readings by hand.",
        "Dieser Eintrag ist keine Gas- oder Ölheizung mit Ablesung von Hand.",
    ),
    "no_calorific_value": (
        "Readings in m³ need the calorific value and the Z-number (settings of the entry).",
        "Zählerstände in m³ brauchen Brennwert und Zustandszahl (Einstellungen des Eintrags).",
    ),
}
ENTRY_FIELD = {
    "name": ("Gas or oil boiler", "Gas- oder Ölheizung"),
    "description": (
        "The Wärmewacht entry with readings by hand.",
        "Der Wärmewacht-Eintrag mit Ablesung von Hand.",
    ),
}
READING_SERVICES = {
    "add_gas_reading": {
        "name": ("Add meter reading (gas, oil)", "Zählerstand eintragen (Gas, Öl)"),
        "description": (
            "Adds a reading of the gas or oil meter or the oil tank level, now or at a time in the past (e.g. from a bill). A reading at the same minute replaces the old one.",
            "Trägt einen Stand des Gas- oder Ölzählers oder den Tankstand ein, jetzt oder zu einem früheren Zeitpunkt (z. B. aus einer Rechnung). Ein Stand zur selben Minute ersetzt den alten.",
        ),
        "fields": {
            "reading": (
                ("Reading", "Zählerstand"),
                (
                    "In the unit of the meter (m³, kWh or litres).",
                    "In der Einheit des Zählers (m³, kWh oder Liter).",
                ),
            ),
            "time": (
                ("Time", "Zeitpunkt"),
                (
                    "Without: now. Times without zone are local time.",
                    "Ohne: jetzt. Zeiten ohne Zone sind Ortszeit.",
                ),
            ),
        },
    },
    "remove_gas_reading": {
        "name": ("Remove meter reading (gas, oil)", "Zählerstand löschen (Gas, Öl)"),
        "description": (
            "Removes the reading at this time (to the minute), e.g. a typo.",
            "Löscht den Stand zu diesem Zeitpunkt (auf die Minute), z. B. einen Tippfehler.",
        ),
        "fields": {
            "time": (
                ("Time", "Zeitpunkt"),
                (
                    "The time of the reading, as shown in the attribute last_reading or the history.",
                    "Zeitpunkt des Stands, wie im Attribut last_reading oder im Verlauf.",
                ),
            ),
        },
    },
}
NOT_FOR_GAS = (
    "This action is for heat pumps; a gas or oil boiler has the heat load only.",
    "Diese Aktion gilt für Wärmepumpen; eine Gas- oder Ölheizung hat nur die Heizlast.",
)
# Burner counters in the gas and oil form (collapsed section).
BURNER_SECTION = {
    "name": ("Burner (optional)", "Brenner (optional)"),
    "description": (
        "How often the burner starts and how long it runs per start, also by outdoor temperature. Counters found on the device of the gas or oil counter are entered by Wärmewacht itself.",
        "Wie oft der Brenner startet und wie lange er je Start läuft, auch nach Außentemperatur. Zähler, die am Gerät des Gas- oder Ölzählers stehen, trägt Wärmewacht selbst ein.",
    ),
    "data": {
        "burner_starts": ("Burner starts", "Brennerstarts"),
        "burner_hours": ("Burner run time", "Brennerlaufzeit"),
    },
    "data_description": {
        "burner_starts": (
            "Counter of the burner starts with long-term statistics (state class total_increasing), e.g. from EMS-ESP or ViCare.",
            "Zähler der Brennerstarts mit Langzeitstatistik (Zustandsklasse total_increasing), z. B. von EMS-ESP oder ViCare.",
        ),
        "burner_hours": (
            "Counter of the burner's operating time in h, min or s, with long-term statistics. With both counters also the run time per start and the starts per burner hour.",
            "Zähler der Betriebszeit des Brenners in h, min oder s, mit Langzeitstatistik. Mit beiden Zählern auch Laufzeit je Start und Starts je Brennerstunde.",
        ),
    },
}
BURNER_ERRORS = {
    "burner_no_statistics": (
        "A burner counter has no long-term statistics (state class total or total_increasing).",
        "Ein Brennerzähler hat keine Langzeitstatistik (Zustandsklasse total oder total_increasing).",
    ),
    "burner_hours_unit": (
        "The burner run time needs a unit of time (h, min or s).",
        "Die Brennerlaufzeit braucht eine Zeiteinheit (h, min oder s).",
    ),
    "burner_starts_unit": (
        "The burner starts need a counter of the starts, usually without a unit; the chosen entity measures something else (temperature, pressure, energy or time).",
        "Die Brennerstarts brauchen einen Zähler der Starts, meist ohne Einheit; die gewählte Entität misst etwas anderes (Temperatur, Druck, Energie oder Zeit).",
    ),
}


# Oil without a counter: litres per burner hour (oil form only).
OIL_PER_HOUR = {
    "name": ("Oil per burner hour", "Öl je Brennerstunde"),
    "description": (
        "No oil counter? Leave the counters above empty and enter how many litres the burner uses per hour of run time; with the burner run time Wärmewacht then estimates the oil consumption. Only for a burner with one stage. Often in the maintenance report (oil throughput in kg/h ÷ 0.84 = l/h). More reliable: litres filled in ÷ burner hours since the previous refill.",
        "Kein Ölzähler? Die Zähler oben leer lassen und eintragen, wie viele Liter der Brenner je Betriebsstunde verbraucht; mit der Brennerlaufzeit schätzt Wärmewacht daraus den Ölverbrauch. Nur für einstufige Brenner. Steht oft im Wartungsprotokoll (Öldurchsatz in kg/h ÷ 0,84 = l/h). Genauer: getankte Liter ÷ Brennerstunden seit der Füllung davor.",
    ),
}
OIL_PER_HOUR_ERRORS = {
    "oil_per_hour_and_meter": (
        '"Oil per burner hour" replaces the oil counter: leave the oil counters and "Readings by hand" empty, or clear "Oil per burner hour".',
        "„Öl je Brennerstunde“ ersetzt den Ölzähler: Ölzähler und „Ablesung von Hand“ leer lassen oder „Öl je Brennerstunde“ leeren.",
    ),
    "oil_per_hour_needs_hours": (
        '"Oil per burner hour" needs the burner run time as well.',
        "„Öl je Brennerstunde“ braucht auch die Brennerlaufzeit.",
    ),
}


def _burner_section(lang: int, *, oil: bool = False) -> dict:
    data = {k: v[lang] for k, v in BURNER_SECTION["data"].items()}
    help_ = {k: v[lang] for k, v in BURNER_SECTION["data_description"].items()}
    if oil:
        data["oil_per_burner_hour"] = OIL_PER_HOUR["name"][lang]
        help_["oil_per_burner_hour"] = OIL_PER_HOUR["description"][lang]
    return {
        "name": BURNER_SECTION["name"][lang],
        "description": BURNER_SECTION["description"][lang],
        "data": data,
        "data_description": help_,
    }


HEAT_LOAD_START = (
    "Without: the window of the heat load sensors (the last complete season, without a usable one the current season so far; gas or oil boiler: the last 365 days).",
    "Ohne: der Zeitraum der Heizlast-Sensoren (die letzte vollständige Saison, ohne verwertbare die laufende bis jetzt; Gas- oder Ölheizung: die letzten 365 Tage).",
)


def _add_gas(data: dict, lang: int) -> None:
    """The gas boiler entry's texts (added after the heat pump's)."""
    data["config"]["step"]["gas"] = {
        "title": GAS_STEP["title"][lang],
        "description": GAS_STEP["description"][lang],
        "data": {k: v[lang] for k, v in GAS_FIELDS.items()},
        "data_description": {k: v[lang] for k, v in GAS_FIELD_HELP.items()},
        "sections": {"burner": _burner_section(lang)},
    }
    data["config"]["error"].update({k: v[lang] for k, v in GAS_ERRORS.items()})
    data["config"]["error"].update({k: v[lang] for k, v in BURNER_ERRORS.items()})
    data["options"]["step"]["gas"] = {
        "title": ("Settings", "Einstellungen")[lang],
        "data": {k: v[0][lang] for k, v in GAS_OPTIONS.items()},
        "data_description": {k: v[1][lang] for k, v in GAS_OPTIONS.items()},
    }
    data["selector"]["source"]["options"]["gas"] = GAS_SOURCE[lang]
    data["selector"]["manual_unit"] = {
        "options": {k: v[lang] for k, v in MANUAL_UNIT_OPTIONS.items()}
    }
    data["entity"]["number"] = {"gas_reading": {"name": GAS_READING[lang]}}
    data["exceptions"].update(
        {k: {"message": v[lang]} for k, v in READING_EXCEPTIONS.items()}
    )
    for key, service in READING_SERVICES.items():
        data["services"][key] = {
            "name": service["name"][lang],
            "description": service["description"][lang],
            "fields": {
                "config_entry": {
                    "name": ENTRY_FIELD["name"][lang],
                    "description": ENTRY_FIELD["description"][lang],
                },
                **{
                    field: {"name": name[lang], "description": help_[lang]}
                    for field, (name, help_) in service["fields"].items()
                },
            },
        }
    data["exceptions"]["not_for_gas"] = {"message": NOT_FOR_GAS[lang]}
    fields = data["services"]["heat_load"]["fields"]
    fields["start"]["description"] = HEAT_LOAD_START[lang]


# Oil boiler (config_flow.async_step_oil, options, actions; oil.py).
OIL_STEP = {
    "title": ("Set up an oil boiler", "Ölheizung einrichten"),
    "description": (
        'Before switching to a heat pump: heat load, heating limit and hot water share from the oil consumption of the last 365 days. Wärmewacht reads the long-term statistics of the counters, so a counter with a long history gives results at once. Choose either a total counter (heating and hot water) or a heating counter. No counter in Home Assistant? Choose "Readings by hand" (oil meter or tank level) and enter it now and then, weekly is best. Or, with a burner run time counter: "Oil per burner hour" under "Burner".',
        "Vor dem Umstieg auf eine Wärmepumpe: Heizlast, Heizgrenze und Warmwasseranteil aus dem Ölverbrauch der letzten 365 Tage. Wärmewacht liest die Langzeitstatistik der Zähler; ein Zähler mit langer Statistik liefert sofort Ergebnisse. Wähle entweder einen Gesamtzähler (Heizen und Warmwasser) oder einen Zähler nur fürs Heizen. Kein Zähler in Home Assistant? Wähle „Ablesung von Hand“ (Ölzähler oder Tankstand) und trag den Stand ab und zu ein, am besten wöchentlich. Oder, mit einem Zähler der Brennerlaufzeit: „Öl je Brennerstunde“ unter „Brenner“.",
    ),
}
OIL_FIELDS = {
    "gas_total": (
        "Oil total (heating and hot water)",
        "Öl gesamt (Heizen und Warmwasser)",
    ),
    "gas_heating": ("Oil heating only", "Öl nur Heizen"),
    "gas_dhw": ("Oil hot water", "Öl Warmwasser"),
    "outdoor_temp": ("Outdoor temperature", "Außentemperatur"),
    "flow_temp": ("Flow temperature", "Vorlauftemperatur"),
    "flow_in_circuit": (
        "Flow sensor sits in the heating circuit (after buffer or mixing valve)",
        "Vorlauffühler sitzt im Heizkreis (hinter Puffer oder Mischer)",
    ),
    "manual_unit": ("Readings by hand", "Ablesung von Hand"),
    "boiler_type": ("Boiler type", "Kesselart"),
    "boiler_efficiency": ("Custom efficiency (Hs)", "Eigener Nutzungsgrad (Hs)"),
}
BOILER_TYPE_HELP = (
    "Gives the efficiency on the gross calorific value: condensing 0.87, low temperature 0.79, constant temperature (mostly before 1990) 0.70, derived from the expenditure factors of DIN V 4701-10 (IWU 2005). The heat load changes in proportion.",
    "Ergibt den Nutzungsgrad bezogen auf den Brennwert: Brennwertkessel 0,87, Niedertemperaturkessel 0,79, Konstanttemperaturkessel (meist vor 1990) 0,70, abgeleitet aus den Aufwandszahlen nach DIN V 4701-10 (IWU 2005). Die Heizlast ändert sich im selben Verhältnis.",
)
OWN_EFFICIENCY_HELP = (
    'Only for "Custom value": the share of the oil that becomes heat, on the gross calorific value.',
    "Nur für „Eigener Wert“: Anteil des Öls, der zu Wärme wird, bezogen auf den Brennwert.",
)
OIL_FIELD_HELP = {
    "gas_total": (
        "An oil meter in litres or a counter in kWh, e.g. the fuel counter of the boiler (EMS-ESP: boiler_gasmeterheat, in HA usually …boiler_gas_meter_heating, named so for oil as well), with statistics. Hot water is estimated from summer days unless you choose a hot water counter.",
        "Ein Ölzähler in Litern oder ein Zähler in kWh, etwa der Brennstoffzähler des Kessels (EMS-ESP: boiler_gasmeterheat, in HA meist …boiler_gas_meter_heating, heißt auch bei Öl so), mit Langzeitstatistik. Warmwasser schätzt Wärmewacht aus Sommertagen, wenn du keinen Warmwasser-Zähler wählst.",
    ),
    "gas_heating": (
        'Only if the boiler counts heating and hot water apart; then add the hot water counter as well. Leave "Oil total" empty.',
        "Nur wenn der Kessel Heizen und Warmwasser getrennt zählt; dann auch den Warmwasser-Zähler eintragen. „Öl gesamt“ bleibt leer.",
    ),
    "gas_dhw": (
        "Optional: oil for hot water, if counted apart (EMS-ESP: boiler_dhw_gasmeter, in HA usually …boiler_dhw_gas_meter).",
        "Optional: Öl für Warmwasser, wenn getrennt gezählt (EMS-ESP: boiler_dhw_gasmeter, in HA meist …boiler_dhw_gas_meter).",
    ),
    "outdoor_temp": (
        "With long-term statistics (state class measurement). A nearby weather station is fine.",
        "Mit Langzeitstatistik (Zustandsklasse measurement). Eine nahe Wetterstation ist in Ordnung.",
    ),
    "flow_temp": (
        "Optional: the flow temperature of the boiler or the heating circuit, with long-term statistics (state class measurement). Gives the flow at 0 °C and at the design temperature – what a heat pump would have to deliver at most. Only with a hot water counter, or with a heating counter if the boiler makes no hot water: a hot water charge lifts the flow. A sensor in the heating circuit needs neither (box below).",
        "Optional: Vorlauftemperatur des Kessels oder des Heizkreises, mit Langzeitstatistik (Zustandsklasse measurement). Ergibt den Vorlauf bei 0 °C und bei Normaußentemperatur – höchstens so viel müsste eine Wärmepumpe liefern. Nur mit Warmwasser-Zähler oder mit Heizen-Zähler, wenn der Kessel kein Warmwasser macht: Eine Warmwasserladung hebt den Vorlauf. Ein Fühler im Heizkreis braucht beides nicht (Haken darunter).",
    ),
    "flow_in_circuit": (
        "Tick it when the sensor measures the flow of the heating circuit, not the boiler outlet (e.g. after a buffer tank or a mixing valve). Then hot water charges do not affect it, and the flow needs no hot water counter: Wärmewacht takes the hours in which the circuit runs (flow at least 25 °C, days below 15 °C), not the burner hours.",
        "Anhaken, wenn der Fühler den Vorlauf des Heizkreises misst, nicht den Kesselaustritt (z. B. hinter Pufferspeicher oder Mischer). Dann heben ihn Warmwasserladungen nicht, und der Vorlauf braucht keinen Warmwasser-Zähler: Wärmewacht nimmt die Stunden, in denen der Heizkreis läuft (Vorlauf ab 25 °C, Tage unter 15 °C), nicht die Brennerstunden.",
    ),
    "manual_unit": (
        'Instead of a counter: an oil meter (litres, counts up), the tank level (litres, counts down) or a counter in kWh. You enter it with the entity "Enter meter reading" or "Enter tank level", or the action "Add meter reading (gas, oil)". With the tank level, after filling up first "Enter refill", then the new level. Each period between two readings of 5 to 35 days is one point of the energy signature.',
        "Statt eines Zählers: Ölzähler (Liter, zählt aufwärts), Tankstand (Liter, zählt abwärts) oder ein Zähler in kWh. Den Stand trägst du über die Entität „Zählerstand eintragen“ bzw. „Tankstand eintragen“ oder die Aktion „Zählerstand eintragen (Gas, Öl)“ ein. Beim Tankstand nach dem Tanken zuerst „Nachfüllen eintragen“, dann den neuen Stand. Jeder Zeitraum zwischen zwei Ablesungen von 5 bis 35 Tagen ist ein Punkt der Energiesignatur.",
    ),
    "boiler_type": BOILER_TYPE_HELP,
    "boiler_efficiency": OWN_EFFICIENCY_HELP,
}
OIL_ERRORS = {
    "oil_none": (
        'Choose an oil counter (total, or heating), readings by hand, or "Oil per burner hour" with the burner run time (section "Burner").',
        "Wähle einen Ölzähler (gesamt oder nur Heizen), die Ablesung von Hand oder „Öl je Brennerstunde“ mit der Brennerlaufzeit (Abschnitt „Brenner“).",
    ),
    "oil_twice": (
        'Either "Oil total" or "Oil heating only", not both.',
        "Entweder „Öl gesamt“ oder „Öl nur Heizen“, nicht beides.",
    ),
    "oil_unit": (
        "A counter has no unit Wh, kWh, MWh or L.",
        "Ein Zähler hat keine Einheit Wh, kWh, MWh oder L.",
    ),
    "oil_no_statistics": (
        "A counter has no long-term statistics (state class total or total_increasing).",
        "Ein Zähler hat keine Langzeitstatistik (Zustandsklasse total oder total_increasing).",
    ),
}
TANK_UNIT_CHANGE = (
    "Tank levels count down, meters count up: the readings entered so far do not fit the other kind. Keep the kind, or delete the entry and set it up again.",
    "Tankstände zählen abwärts, Zähler aufwärts: Die bisher eingetragenen Stände passen nicht zur anderen Art. Behalte die Art oder lösche den Eintrag und richte ihn neu ein.",
)
EFFICIENCY_MISSING = (
    'For "Custom value", enter the efficiency.',
    "Für „Eigener Wert“ den Nutzungsgrad eintragen.",
)
OIL_ABORT = (
    'This counter already has the entry "{title}". A second entry is not needed: add entities (flow temperature, hot water counter) there under ⋮ → Reconfigure, the design outdoor temperature and the price under the gear (Configure). Was it set up as a gas boiler? The fuel cannot be changed: delete that entry, then set up the oil boiler.',
    "Für diesen Zähler gibt es schon den Eintrag „{title}“. Ein zweiter ist nicht nötig: Entitäten (Vorlauftemperatur, Warmwasser-Zähler) dort unter ⋮ → Neu konfigurieren nachtragen, Normaußentemperatur und Preis unter dem Zahnrad (Konfigurieren). Ist er als Gasheizung eingerichtet? Den Brennstoff kann man nicht ändern: den Eintrag löschen, dann die Ölheizung einrichten.",
)
OIL_OPTIONS = {
    "boiler_type": (("Boiler type", "Kesselart"), BOILER_TYPE_HELP),
    "kwh_per_litre": (
        ("Energy per litre (Hs)", "Energie je Liter (Hs)"),
        (
            "Gross calorific value of heating oil EL: 10.66 kWh/l (net 10 kWh/l after HeizkostenV, ratio 0.938 after the KfW/BAFA infosheet). Change it only if your dealer names another value.",
            "Brennwert von Heizöl EL: 10,66 kWh/l (Heizwert 10 kWh/l nach HeizkostenV, Umrechnung 0,938 nach KfW/BAFA-Infoblatt). Nur ändern, wenn dein Händler einen anderen Wert nennt.",
        ),
    ),
    "boiler_efficiency": (
        ("Custom efficiency (Hs)", "Eigener Nutzungsgrad (Hs)"),
        OWN_EFFICIENCY_HELP,
    ),
    "design_outdoor_temp": (
        ("Design outdoor temperature", "Normaußentemperatur"),
        (
            "From DIN/TS 12831-1 for your postcode (e.g. the BWP climate map). Without it the heat load is given per kelvin only.",
            "Aus DIN/TS 12831-1 für deine Postleitzahl (z. B. BWP-Klimakarte). Ohne sie nur die Heizlast je Kelvin.",
        ),
    ),
    "oil_price": (
        ("Oil price", "Ölpreis"),
        (
            "Gross per 100 litres, as dealers quote it (e.g. for 3000 l): 105 for €1.05 per litre.",
            "Brutto je 100 Liter, wie bei Händlern üblich (z. B. bei 3000 l Abnahme): 105 für 1,05 € je Liter.",
        ),
    ),
}
OIL_SOURCE = ("Oil boiler (before switching)", "Ölheizung (vor dem Umstieg)")
OIL_MANUAL_UNIT_OPTIONS = {
    "l": ("Oil meter in litres", "Ölzähler in Litern"),
    "tank": ("Tank level in litres", "Tankstand in Litern"),
}
BOILER_TYPE_OPTIONS = {
    "condensing": ("Condensing boiler (0.87)", "Brennwertkessel (0,87)"),
    "low_temperature": (
        "Low temperature boiler (0.79)",
        "Niedertemperaturkessel (0,79)",
    ),
    "constant_temperature": (
        "Constant temperature boiler (0.70)",
        "Konstanttemperaturkessel (0,70)",
    ),
    "custom": ("Custom value", "Eigener Wert"),
}
# Number entities of a tank level read by hand: (en, de, icon).
OIL_NUMBERS = {
    "tank_level": (
        "Enter tank level",
        "Tankstand eintragen",
        "mdi:storage-tank-outline",
    ),
    "oil_refill": ("Enter refill", "Nachfüllen eintragen", "mdi:tanker-truck"),
}
# Sensors with a name of their own for oil (gas_sensor.OIL_NAMES): (en, de, icon).
OIL_SENSORS = {
    "oil_consumption_year": ("Heating oil 365 days", "Heizöl 365 Tage", "mdi:oil"),
    "oil_cost_year": ("Oil cost 365 days", "Ölkosten 365 Tage", "mdi:cash"),
}
TANK_EXCEPTIONS = {
    "tank_rising": (
        "The tank levels do not fit the refills: a level lies more than 100 litres above what the earlier levels and the refills explain. A refill not entered? Enter the refill first (at a time before the level after it), then the level.",
        "Die Tankstände passen nicht zu den Nachfüllungen: Ein Stand liegt mehr als 100 Liter über dem, was die Stände davor und die Nachfüllungen erklären. Nachfüllen vergessen? Erst das Nachfüllen eintragen (Zeitpunkt vor dem Stand danach), dann den Stand.",
    ),
    "refill_not_positive": (
        "A refill needs more than 0 litres.",
        "Eine Nachfüllung braucht mehr als 0 Liter.",
    ),
    "refill_not_found": (
        "There is no refill at this time (to the minute).",
        "Zu diesem Zeitpunkt (auf die Minute) gibt es keine Nachfüllung.",
    ),
    "not_tank": (
        "This entry is not an oil boiler with the tank level read by hand.",
        "Dieser Eintrag ist keine Ölheizung mit Tankstand von Hand.",
    ),
}
TANK_ENTRY_FIELD = {
    "name": ("Oil boiler", "Ölheizung"),
    "description": (
        "The Wärmewacht entry with the tank level read by hand.",
        "Der Wärmewacht-Eintrag mit Tankstand von Hand.",
    ),
}
REFILL_SERVICES = {
    "add_oil_refill": {
        "name": ("Add oil refill", "Öl-Nachfüllung eintragen"),
        "description": (
            "Adds a refill of the oil tank, now or at a time in the past (e.g. from the delivery note). A refill at the same minute replaces the old one; a tank level at the same minute counts as read after the refill.",
            "Trägt eine Nachfüllung des Öltanks ein, jetzt oder zu einem früheren Zeitpunkt (z. B. vom Lieferschein). Eine Nachfüllung zur selben Minute ersetzt die alte; ein Tankstand zur selben Minute gilt als nach dem Nachfüllen abgelesen.",
        ),
        "fields": {
            "litres": (
                ("Litres", "Liter"),
                (
                    "Amount filled in, as on the delivery note.",
                    "Getankte Menge, wie auf dem Lieferschein.",
                ),
            ),
            "time": (
                ("Time", "Zeitpunkt"),
                (
                    "Without: now. Times without zone are local time.",
                    "Ohne: jetzt. Zeiten ohne Zone sind Ortszeit.",
                ),
            ),
        },
    },
    "remove_oil_refill": {
        "name": ("Remove oil refill", "Öl-Nachfüllung löschen"),
        "description": (
            "Removes the refill at this time (to the minute), e.g. a typo.",
            "Löscht die Nachfüllung zu diesem Zeitpunkt (auf die Minute), z. B. einen Tippfehler.",
        ),
        "fields": {
            "time": (
                ("Time", "Zeitpunkt"),
                (
                    "The time of the refill, as shown in the attribute last_refill or the history.",
                    "Zeitpunkt der Nachfüllung, wie im Attribut last_refill oder im Verlauf.",
                ),
            ),
        },
    },
}


def _add_oil(data: dict, lang: int) -> None:
    """The oil boiler's texts (after the gas boiler's)."""
    data["config"]["step"]["oil"] = {
        "title": OIL_STEP["title"][lang],
        "description": OIL_STEP["description"][lang],
        "data": {k: v[lang] for k, v in OIL_FIELDS.items()},
        "data_description": {k: v[lang] for k, v in OIL_FIELD_HELP.items()},
        "sections": {"burner": _burner_section(lang, oil=True)},
    }
    data["config"]["error"].update({k: v[lang] for k, v in OIL_ERRORS.items()})
    data["config"]["error"].update({k: v[lang] for k, v in OIL_PER_HOUR_ERRORS.items()})
    data["config"]["error"]["boiler_efficiency_missing"] = EFFICIENCY_MISSING[lang]
    data["config"]["error"]["tank_unit_change"] = TANK_UNIT_CHANGE[lang]
    data["config"]["abort"]["oil_already_configured"] = OIL_ABORT[lang]
    data["options"]["step"]["oil"] = {
        "title": ("Settings", "Einstellungen")[lang],
        "description": data["options"]["step"]["init"]["description"],
        "data": {k: v[0][lang] for k, v in OIL_OPTIONS.items()},
        "data_description": {k: v[1][lang] for k, v in OIL_OPTIONS.items()},
    }
    data["options"].setdefault("error", {})["boiler_efficiency_missing"] = (
        EFFICIENCY_MISSING[lang]
    )
    data["selector"]["source"]["options"]["oil"] = OIL_SOURCE[lang]
    data["selector"]["manual_unit"]["options"].update(
        {k: v[lang] for k, v in OIL_MANUAL_UNIT_OPTIONS.items()}
    )
    data["selector"]["boiler_type"] = {
        "options": {k: v[lang] for k, v in BOILER_TYPE_OPTIONS.items()}
    }
    data["entity"]["number"].update(
        {k: {"name": v[lang]} for k, v in OIL_NUMBERS.items()}
    )
    data["entity"]["sensor"].update(
        {k: {"name": v[lang]} for k, v in OIL_SENSORS.items()}
    )
    data["exceptions"].update(
        {k: {"message": v[lang]} for k, v in TANK_EXCEPTIONS.items()}
    )
    for key, service in REFILL_SERVICES.items():
        data["services"][key] = {
            "name": service["name"][lang],
            "description": service["description"][lang],
            "fields": {
                "config_entry": {
                    "name": TANK_ENTRY_FIELD["name"][lang],
                    "description": TANK_ENTRY_FIELD["description"][lang],
                },
                **{
                    field: {"name": name[lang], "description": help_[lang]}
                    for field, (name, help_) in service["fields"].items()
                },
            },
        }


# Single texts: {dotted path: (en, de)}.
TEXTS = {
    # Check after saving changed rooms (config_flow, step rooms_check).
    "options.step.rooms_check.title": (
        "Heating curve check: is this right?",
        "Heizkurve prüfen: Passt das?",
    ),
    "options.step.rooms_check.description": (
        "Wärmewacht found these rooms, with their values right now:\n\n{check}\n\n"
        "The widest valve of a room counts. A room without a known valve counts as "
        "a lead room with its valve fully open. Valves or thermostats not recognised? "
        "Feel free to let us know ([issue]({issues_url}), with integration and "
        "device), then Wärmewacht will read them in future.",
        "Diese Räume hat Wärmewacht gefunden, mit den Werten von gerade eben:\n\n"
        "{check}\n\nJe Raum zählt das am weitesten offene Ventil. Ein Raum ohne "
        "bekanntes Ventil zählt als Leitraum mit ganz offenem Ventil. Ventile oder "
        "Thermostate nicht erkannt? Gib gern Bescheid ([Issue]({issues_url}), mit "
        "Integration und Gerät), dann liest Wärmewacht sie künftig mit.",
    ),
    "options.step.rooms_check.menu_options.rooms_ok": (
        "Right, save",
        "Passt, speichern",
    ),
    "options.step.rooms_check.menu_options.rooms_change": (
        "Change",
        "Ändern",
    ),
    "config.error.own_entity": (
        "A sensor of Wärmewacht itself is chosen as a source: the entry would read its own results. Choose the entities of the heat pump or the boiler.",
        "Als Quelle ist ein Sensor von Wärmewacht selbst gewählt: Der Eintrag würde seine eigenen Ergebnisse lesen. Bitte die Entitäten der Wärmepumpe bzw. der Therme wählen.",
    ),
    "config.error.boiler_without_heat_pump": (
        "The boiler needs the heat pump's heating meter (heat heating): its heat is compared with the heat pump's.",
        "Der Kessel braucht den Wärmezähler Heizen der Wärmepumpe: Seine Wärme wird mit der der Wärmepumpe verglichen.",
    ),
    "config.abort.gas_already_configured": (
        'This gas meter already has the entry "{title}". A second entry is not needed: add entities (flow temperature, hot water counter) there under ⋮ → Reconfigure, the design outdoor temperature and prices under the gear (Configure).',
        "Für diesen Gaszähler gibt es schon den Eintrag „{title}“. Ein zweiter ist nicht nötig: Entitäten (Vorlauftemperatur, Warmwasser-Zähler) dort unter ⋮ → Neu konfigurieren nachtragen, Normaußentemperatur und Preise unter dem Zahnrad (Konfigurieren).",
    ),
    "options.step.init.description": (
        "{summary}\n\nMeters and sensors are not changed here: swap, add or remove them on the entry under ⋮ → Reconfigure.",
        "{summary}\n\nZähler und Sensoren änderst du nicht hier: Tauschen, ergänzen oder entfernen geht beim Eintrag unter ⋮ → Neu konfigurieren.",
    ),
    "options.step.init.data.boiler_efficiency": (
        "Boiler efficiency",
        "Kesselnutzungsgrad",
    ),
    "options.step.init.data_description.boiler_efficiency": (
        "Only for boiler heat from fuel: heat = fuel × efficiency, on the gross calorific value (Hs) as the boiler counts its fuel. 0.87: field value of condensing gas boilers (DBU 2004), taken over for oil; a boiler that runs short and in pieces in a hybrid system reaches less.",
        "Nur für Kesselwärme aus dem Brennstoff: Wärme = Brennstoff × Nutzungsgrad, auf den Brennwert (Hs) bezogen wie der Brennstoffzähler des Kessels. 0,87: Feldwert von Gas-Brennwertkesseln (DBU 2004), für Öl übernommen; ein Kessel, der in einer Hybridanlage kurz und gestückelt läuft, erreicht weniger.",
    ),
    "options.step.gas.description": (
        "{summary}\n\nMeters and sensors are not changed here: swap, add or remove them on the entry under ⋮ → Reconfigure.",
        "{summary}\n\nZähler und Sensoren änderst du nicht hier: Tauschen, ergänzen oder entfernen geht beim Eintrag unter ⋮ → Neu konfigurieren.",
    ),
    "issues.own_entity.title": (
        "Wärmewacht: own sensor as a source",
        "Wärmewacht: eigener Sensor als Quelle",
    ),
    "issues.own_entity.description": (
        "The heat pump {name} uses sensors of Wärmewacht itself as a source: {entities}. It would read its own results, so they are ignored. Remove them under Devices & services → Wärmewacht → Reconfigure (leave the field empty or choose the heat pump's entity). Figures already booked from them stay.",
        "Die Wärmepumpe {name} nutzt Sensoren von Wärmewacht selbst als Quelle: {entities}. Sie würde damit ihre eigenen Ergebnisse lesen, deshalb werden sie nicht ausgewertet. Unter Geräte & Dienste → Wärmewacht → Neu konfigurieren entfernen (Feld leer lassen oder die Entität der Wärmepumpe wählen). Was damit schon gebucht wurde, bleibt.",
    ),
}


def _set(data: dict, path: str, value: str) -> None:
    *parents, last = path.split(".")
    for part in parents:
        data = data.setdefault(part, {})
    # A text the tables already make belongs there, not here.
    assert last not in data, f"{path} is generated already"
    data[last] = value


# The options form again, with a hint under the PV section: meters
# suggested from a sister integration, or where to get them (config_flow).
COST_HINTS = {
    "init_tarifwacht": (
        "Meters suggested from Tarifwacht “{entry}” – please check. The split only starts once you also choose the grid import meter.",
        "Zähler vorbelegt aus Tarifwacht „{entry}“ – bitte prüfen. Die Aufteilung beginnt erst, wenn du auch den Netzbezug-Zähler wählst.",
    ),
    "init_einspeisewacht": (
        "Meters suggested from Einspeisewacht “{entry}” – please check. The split only starts once you also choose the grid import meter.",
        "Zähler vorbelegt aus Einspeisewacht „{entry}“ – bitte prüfen. Die Aufteilung beginnt erst, wenn du auch den Netzbezug-Zähler wählst.",
    ),
    "init_tip": (
        "Tip: if you also use [Tarifwacht]({tarifwacht_url}) or [Einspeisewacht]({einspeisewacht_url}), these fields are filled in already.",
        "Tipp: Nutzt du auch [Tarifwacht]({tarifwacht_url}) oder [Einspeisewacht]({einspeisewacht_url}), sind diese Felder schon ausgefüllt.",
    ),
}


def _add_cost_hints(data: dict, lang: int) -> None:
    steps = data["options"]["step"]
    init = steps["init"]
    for step_id, hint in COST_HINTS.items():
        variant = copy.deepcopy(init)
        pv = variant["sections"]["pv"]
        pv["description"] = pv["description"] + "\n\n" + hint[lang]
        steps[step_id] = variant


# Reconfigure: entities of the entry were gone, the template found them again.
MOVED_HINT = (
    "Some entities of this entry are gone, the template found the heat pump again "
    "(e.g. after the source changed its naming): {moved}. Check and take them over "
    "with OK. What Wärmewacht has counted so far stays; the old counters keep "
    "their statistics for the look-back.",
    "Einige Entitäten dieses Eintrags gibt es nicht mehr, die Vorlage hat die "
    "Wärmepumpe neu gefunden (z. B. nach einem geänderten Namensformat in der "
    "Quelle): {moved}. Prüfen und mit OK übernehmen. Was Wärmewacht bisher gezählt "
    "hat, bleibt; die alten Zähler behalten ihre Statistik für den Rückblick.",
)


def build(lang: int) -> dict:
    data = _build(lang)
    steps = data["config"]["step"]
    # The first step again, with the hint on disabled entities (config_flow).
    user = steps["user"]
    steps["user_disabled"] = {
        **user,
        "description": user["description"] + "\n\n" + DISABLED_HINT[lang],
    }
    # The entities step again, with the entities found anew (reconfigure).
    entities = steps["entities"]
    steps["entities_moved"] = {
        **entities,
        "description": MOVED_HINT[lang] + "\n\n" + entities["description"],
    }
    _add_gas(data, lang)
    for path, texts in TEXTS.items():
        _set(data, path, texts[lang])
    # After the single texts: the variants copy the whole options form.
    _add_cost_hints(data, lang)
    # After the single texts: the oil step reuses the options description.
    _add_oil(data, lang)
    return data


def icons() -> dict:
    sensor = {}
    for scope, (_, _, icon) in SCOPES.items():
        for period in PERIODS:
            sensor[f"ratio_{scope}_{period}"] = {"default": icon}
    sensor.update({k: {"default": v[2]} for k, v in SENSORS.items()})
    sensor.update({k: {"default": v[2]} for k, v in HYBRID_SENSORS.items()})
    sensor.update({f"{k}_status": {"default": v[2]} for k, v in STATUS.items()})
    sensor.update({k: {"default": v[2]} for k, v in OIL_SENSORS.items()})
    return {
        "entity": {
            "binary_sensor": {k: {"default": v[2]} for k, v in BINARY.items()},
            "button": {k: {"default": v[2]} for k, v in BUTTONS.items()},
            "number": {
                "gas_reading": {"default": "mdi:counter"},
                **{k: {"default": v[2]} for k, v in OIL_NUMBERS.items()},
            },
            "sensor": sensor,
        },
        "services": {
            "report": {"service": "mdi:file-chart-outline"},
            "performance_curve": {"service": "mdi:chart-bell-curve-cumulative"},
            "heat_load": {"service": "mdi:home-thermometer"},
            "add_gas_reading": {"service": "mdi:counter"},
            "remove_gas_reading": {"service": "mdi:delete-outline"},
            "add_oil_refill": {"service": "mdi:tanker-truck"},
            "remove_oil_refill": {"service": "mdi:delete-outline"},
        },
    }


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


write(ROOT / "strings.json", build(0))
write(ROOT / "translations" / "en.json", build(0))
write(ROOT / "translations" / "de.json", build(1))
write(ROOT / "icons.json", icons())
print("ok")
