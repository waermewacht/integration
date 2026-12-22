/*
 * Wärmewacht cards: the figures of one heat pump in small cards per topic,
 * without extra cards from HACS. Served and registered by the integration
 * itself (no Lovelace resource to add). A card finds its entities by device
 * and translation key, so the language of Home Assistant and renamed entity
 * ids do not matter; states are formatted by Home Assistant (locale, unit,
 * translated states).
 *
 *   type: custom:waermewacht-ratios-card   (… -now-, -health-, -cycling-,
 *         -dhw-, -costs-, -hybrid-, -analysis-, -months-card)
 *   device_id: <optional: the only Wärmewacht device otherwise>
 *   title: <optional; a single space hides the heading>
 *
 *   type: custom:waermewacht-boiler-card  (a gas or oil boiler entry)
 *
 *   type: custom:waermewacht-card        (all topics in one card)
 *   sections: [now, ratios, health, cycling, dhw, costs, hybrid, analysis, months]
 *
 * Two kinds of devices: heat pumps (all topics but "boiler") and gas or oil
 * boilers before the switch (only "boiler"). A card shows the kind its
 * topics are for; the card with all topics follows the chosen device.
 */

// The integration loads the file with "?v=<version>" (cards.py).
const CARD_VERSION = new URL(import.meta.url).searchParams.get("v") || "dev";
const DOMAIN = "waermewacht";
const TOPICS = ["now", "ratios", "health", "cycling", "dhw", "costs", "hybrid", "analysis", "months", "boiler"];
const WIDE = new Set(["ratios", "analysis", "months", "boiler"]);
// Thresholds of the energy signature (heat_load.py), for "2 of 8 weeks".
const SIGNATURE_NEEDS = { weeks: 8, spread: 10, frost_days: 5 };
// Complete days the projection of starts per year needs (cycling.py).
const PROJECTION_DAYS = 7;

const TEXT = {
  de: {
    noDevice: "Kein Wärmewacht-Gerät gefunden.",
    onlyBoiler: "Diese Karte zeigt Wärmepumpen. Für eine Gas- oder Ölheizung gibt es die Karte „Wärmewacht Gas- und Ölheizung“.",
    onlyPump: "Diese Karte zeigt eine Gas- oder Ölheizung. Für Wärmepumpen gibt es die übrigen Wärmewacht-Karten.",
    nothing: "Keine Daten für diese Karte.",
    topics: {
      now: "Jetzt",
      ratios: "Arbeitszahlen",
      health: "Gesundheit",
      cycling: "Takte",
      dhw: "Warmwasser",
      costs: "Kosten",
      hybrid: "Hybridanlage",
      analysis: "Kennlinie und Heizlast",
      months: "Wärme und Strom je Monat",
      boiler: "Gas- und Ölheizung",
    },
    describe: {
      now: "Betriebsart, Kompressor und Temperaturen der Wärmepumpe.",
      ratios: "Arbeitszahlen heute, Monat, Saison und gesamt als Tabelle.",
      health: "Befunde des Gesundheits-Checks mit Kennzahl.",
      cycling: "Starts, Laufzeiten, Abtauungen und Spreizung.",
      dhw: "Letzte Warmwasserladung und die Ladungen der letzten 30 Tage.",
      costs: "Stromkosten, Wärmekosten und Ersparnis gegenüber dem alten Kessel.",
      hybrid: "Anteil der Wärmepumpe und Wärme des Kessels (Hybridanlage).",
      analysis: "AZ-Kennlinie, Energiesignatur und Heizlast.",
      months: "Wärme und Strom je Monat mit Arbeitszahl und Außentemperatur, aus der Langzeitstatistik.",
      boiler: "Heizlast, Heizgrenze, Energiesignatur und Kosten einer Gas- oder Ölheizung vor dem Umstieg.",
      all: "Alle Themen in einer Karte.",
    },
    periods: { today: "Heute", month: "Monat", season: "Saison", total: "Gesamt" },
    scopes: { heating: "Heizen", dhw: "Warmwasser", combined: "beides", cooling: "Kühlen" },
    checks: {
      efficiency_drop: "Effizienz",
      aux_mild_weather: "Heizstab bei milder Witterung",
      aux_dhw_charges: "Heizstab bei Warmwasser",
      dhw_efficiency_drop: "Warmwasser gegen Vorjahr",
      cycling_problem: "Takten",
      status_messages: "Statusmeldungen",
      pressure_drop: "Anlagendruck",
      heating_curve_high: "Heizkurve",
    },
    tiles: {
      activity: "Betriebsart",
      compressor: "Kompressor",
      outdoor_temp: "Außen",
      flow_temp: "Vorlauf",
      return_temp: "Rücklauf",
      dhw_temp: "Speicher",
      heat_power: "Wärme",
      electric_power: "Strom",
      starts_today: "Starts heute",
      runtime_today: "Laufzeit heute",
      run_minutes_today: "Laufzeit je Start heute",
      shortest_pause_today: "Kürzeste Pause heute",
      short_runs_today: "Kurzläufe heute",
      defrosts_today: "Abtauungen heute",
      spread_7d: "Spreizung 7 Tage",
      starts_season: "Starts Saison",
      continuous_below: "Läuft durch unter",
      short_runs_from: "Kurzläufe ab",
      starts_per_year: "Starts pro Jahr",
      run_minutes_week: "Lauf/Start 7 Tage",
      standby_power_7d: "Stillstand 7 Tage",
      ratio_dhw_last_charge: "Letzte Ladung",
      ratio_dhw_charges_30d: "Ladungen 30 Tage",
      cost_today: "Strom heute",
      cost_yesterday: "Strom gestern",
      cost_month: "Strom Monat",
      cost_season: "Strom Saison",
      heat_cost_season: "Wärme je kWh Saison",
      gas_savings_season: "Ersparnis Kessel Saison",
      heat_pump_share_month: "Anteil WP Monat",
      heat_pump_share_season: "Anteil WP Saison",
      boiler_heat_heating: "Kessel Heizen",
      boiler_heat_dhw: "Kessel Warmwasser",
      heat_load_per_kelvin: "Heizlast je Kelvin",
      heat_load_design: "Heizlast Norm",
      heating_limit: "Heizgrenze",
      heat_per_degree_day_season: "Wärme je Gradtag",
      flow_at_zero: "Vorlauf bei 0 °C",
      oversize_factor: "Leistung/Heizlast",
      efficiency_factor: "Gütegrad Heizen",
      gas_heat_load_per_kelvin: "Heizlast je Kelvin",
      gas_heat_load_design: "Heizlast Norm",
      gas_heating_limit: "Heizgrenze",
      gas_heat_per_degree_day: "Wärme je Gradtag",
      gas_flow_at_zero: "Vorlauf bei 0 °C",
      gas_flow_at_design: "Vorlauf Normaußentemp.",
      gas_dhw_share: "Warmwasseranteil",
      gas_consumption_year: "Gas 365 Tage",
      oil_consumption_year: "Heizöl 365 Tage",
      gas_cost_year: "Gaskosten",
      oil_cost_year: "Ölkosten",
      gas_burner_starts_per_day: "Starts je Tag",
      gas_burner_hours_per_day: "Laufzeit je Tag",
      gas_burner_minutes_per_start: "Laufzeit je Start",
      gas_burner_starts_per_hour: "Starts je Stunde",
    },
    // Tooltips (title) of the tiles and the ratio table, one sentence each.
    hints: {
      activity: "Was die Wärmepumpe gerade macht, und seit wann.",
      compressor: "Ob der Kompressor gerade läuft.",
      heat_power: "Wärmeleistung, die die Wärmepumpe gerade abgibt.",
      electric_power: "Elektrische Leistung, die die Wärmepumpe gerade aufnimmt.",
      outdoor_temp: "Außentemperatur, mit der Wärmewacht rechnet.",
      flow_temp: "Temperatur am Austritt der Wärmepumpe.",
      return_temp: "Temperatur am Eintritt der Wärmepumpe.",
      dhw_temp: "Temperatur im Warmwasserspeicher.",
      cost_today: "Aller Strom der Wärmepumpe heute mal Strompreis, mit Stillstand und Heizstab. „eigen“: Strom aus PV oder Akku; die laufende Stunde zählt als Netzstrom, bis Home Assistant sie in die Statistik geschrieben hat.",
      cost_yesterday: "Aller Strom der Wärmepumpe gestern mal Strompreis, mit Stillstand und Heizstab. „eigen“: Strom aus PV oder Akku. „Eigenanteil Heizen 8 %“: 8 % des Heizstroms kamen aus PV oder Akku.",
      cost_month: "Aller Strom der Wärmepumpe mal Strompreis, mit Stillstand und Heizstab. „eigen“: Strom aus PV oder Akku. „Eigenanteil Heizen 8 %“: 8 % des Heizstroms kamen aus PV oder Akku.",
      cost_season: "Aller Strom der Wärmepumpe mal Strompreis, mit Stillstand und Heizstab. „eigen“: Strom aus PV oder Akku. „Eigenanteil Heizen 8 %“: 8 % des Heizstroms kamen aus PV oder Akku.",
      heat_cost_season: "Was eine kWh Wärme für Heizen und Warmwasser in dieser Saison gekostet hat.",
      gas_savings_season: "Was dieselbe Wärme mit dem alten Gas- oder Ölkessel mehr gekostet hätte.",
      starts_today: "Wie oft der Kompressor heute angelaufen ist.",
      runtime_today: "Wie lange der Kompressor heute lief.",
      run_minutes_today: "Mittlere Dauer der Läufe, die heute endeten. Lange Läufe sind gut.",
      shortest_pause_today: "Kürzeste Zeit heute zwischen dem Ende eines Laufs und dem nächsten Start.",
      short_runs_today: "Läufe heute unter der Kurzlauf-Grenze (Einstellung, Vorgabe 10 min). Viele davon belasten den Kompressor.",
      defrosts_today: "Wie oft die Außeneinheit heute das Eis abgetaut hat. Bei Frost und hoher Luftfeuchte normal.",
      spread_7d: "Vorlauf minus Rücklauf im Heizbetrieb an kalten Tagen. Im Feldtest meist 3–10 K; Hydraulik und Fühlerort prägen den Wert.",
      starts_per_year: "Starts der letzten 12 Monate, sonst hochgerechnet, eingeordnet im Fraunhofer-Feldtest.",
      starts_season: "Starts seit Saisonbeginn, laut Zähler der Wärmepumpe.",
      standby_power_7d: "Mittlere Leistung bei stehendem Kompressor (Regelung, Pumpen, Kurbelwannenheizung).",
      continuous_below: "Unter dieser Außentemperatur läuft der Kompressor im Heizbetrieb fast ohne Pause.",
      short_runs_from: "Ab dieser Außentemperatur sind die Läufe im Mittel kürzer als die Kurzlauf-Grenze.",
      ratio_dhw_last_charge: "Arbeitszahl der zuletzt beendeten Warmwasserladung: Wärme durch Strom, mit Heizstab.",
      ratio_dhw_charges_30d: "Arbeitszahl aller normalen Ladungen der letzten 30 Tage, ohne Desinfektion.",
      dhw_colder_saving: "Strom im Jahr, den ein um 2 K kühlerer Speicher sparen würde.",
      heat_load_per_kelvin: "Wie viel Wärme das Haus je Grad Unterschied zwischen innen und außen braucht.",
      heat_load_design: "Heizleistung, die das Haus bei Normaußentemperatur braucht.",
      heating_limit: "Ab dieser Außentemperatur muss das Haus nicht mehr heizen.",
      heat_per_degree_day_season: "Heizwärme je Gradtag. Damit lassen sich Saisons trotz verschiedenem Wetter vergleichen.",
      flow_at_zero: "Die gemessene Heizkurve als eine Zahl: der Vorlauf an einem Tag mit 0 °C. Niedriger ist effizienter.",
      oversize_factor: "Heizleistung laut Datenblatt geteilt durch die Heizlast. Im Feldtest im Mittel 1,5; viel mehr heißt eher Takten.",
      efficiency_factor: "Wie nah die Wärmepumpe an der physikalisch bestmöglichen Arbeitszahl liegt. Wetter und Heizkurve fallen dabei heraus.",
      lower_flow_saving: "Strom, den ein um 2 K niedrigerer Vorlauf in der Saison gespart hätte. Ob die Räume dann warm genug wären, zeigt „Heizkurve prüfen“.",
      heat_pump_share_month: "Anteil der Heizwärme, den die Wärmepumpe statt des Kessels geliefert hat.",
      heat_pump_share_season: "Anteil der Heizwärme, den die Wärmepumpe statt des Kessels geliefert hat.",
      boiler_heat_heating: "Wärme, die der Kessel laut eigenem Zähler abgegeben hat.",
      boiler_heat_dhw: "Wärme, die der Kessel laut eigenem Zähler abgegeben hat.",
      gas_heat_load_per_kelvin: "Wie viel Wärme das Haus je Grad Unterschied zwischen innen und außen braucht, aus dem Verbrauch gerechnet.",
      gas_heat_load_design: "Heizleistung, die das Haus bei Normaußentemperatur braucht, aus dem Verbrauch gerechnet.",
      gas_heating_limit: "Ab dieser Außentemperatur muss das Haus nicht mehr heizen.",
      gas_heat_per_degree_day: "Heizwärme je Gradtag. Damit lassen sich Jahre trotz verschiedenem Wetter vergleichen.",
      gas_flow_at_zero: "Der Vorlauf, den der Kessel an einem Tag mit 0 °C fährt. Eine Wärmepumpe müsste höchstens das liefern.",
      gas_flow_at_design: "Derselbe Vorlauf, verlängert bis zur Normaußentemperatur.",
      gas_dhw_share: "Anteil des Gases bzw. Öls, der ins Warmwasser geht.",
      gas_consumption_year: "Verbrauch der letzten 365 Tage.",
      oil_consumption_year: "Verbrauch der letzten 365 Tage.",
      gas_cost_year: "Kosten der letzten 365 Tage, mit Grundpreis.",
      oil_cost_year: "Kosten der letzten 365 Tage, mit Grundpreis.",
      gas_burner_starts_per_day: "Wie oft der Brenner am Tag startet, fürs Heizen und Warmwasser; Mittel der letzten 7 Tage.",
      gas_burner_hours_per_day: "Wie lange der Brenner am Tag läuft; Mittel der letzten 7 Tage.",
      gas_burner_minutes_per_start: "Wie lange der Brenner je Start läuft, letzte 7 Tage. Kurze Läufe heißen: Der Kessel taktet.",
      gas_burner_starts_per_hour: "Starts je Stunde Brennerlaufzeit, letzte 7 Tage. An milden Tagen taktet jeder Kessel, dessen kleinste Leistung über dem Bedarf liegt – die Tabelle darunter zeigt es nach Außentemperatur.",
      scope_heating: "Wärme fürs Heizen durch den Strom dafür, ohne Stillstand.",
      scope_dhw: "Wärme fürs Warmwasser durch den Strom dafür, ohne Stillstand.",
      scope_combined: "Heizen und Warmwasser zusammen, mit dem Strom im Stillstand – deshalb unter beiden Einzelwerten.",
      scope_cooling: "Leistungszahl Kühlen: entzogene Wärme durch Strom. Zählt nie in die Arbeitszahl.",
      period_today: "Seit Mitternacht; schwankt stark.",
      period_month: "Seit Monatsbeginn.",
      period_season: "Seit Saisonbeginn (Einstellung, Vorgabe 1. Juli).",
      period_total: "Seit es Daten gibt.",
    },
    progress: {
      weeks: (have, need) => `${have} von ${need} Wochen`,
      spread: (have, need) => `Spanne ${have} von ${need} K`,
      frost_days: (have, need) => `${have} von ${need} Frosttagen`,
    },
    preliminaryLine: "Gerade (vorläufig)",
    preliminaryValue: (v) => `vorläufig ${v}`,
    litres: (v) => `${v} Liter`,
    days: (n) => `erst ${n} Tage`,
    burnerRecent: "Brenner (letzte 7 Tage)",
    burnerBands: "Brenner nach Außentemperatur (Tagesmittel, letzte 365 Tage)",
    burnerHead: { outdoor: "Außen", days: "Tage", starts_per_day: "Starts/Tag", minutes_per_start: "min/Start", starts_per_burner_hour: "Starts/h", hours_per_day: "h/Tag" },
    bandBelow: (v) => `unter ${v} °C`,
    bandFrom: (v) => `ab ${v} °C`,
    band: (a, b) => `${a} bis ${b} °C`,
    // Starts per year: a projection from 7 days, placed in the Fraunhofer
    // field test (WP-QS 2024) - an orientation, not a check.
    projected: (days, cls) => `aus ${days} Tagen × 365, grob${cls ? ` · Feldtest: ${cls}` : ""}`,
    projectedHeatingDays: (days, cls) => `hochgerechnet mit ${days} Heiztagen${cls ? ` · Feldtest: ${cls}` : ""}`,
    lastTwelveMonths: (cls) => `letzte 12 Monate${cls ? ` · Feldtest: ${cls}` : ""}`,
    projectionDays: (have, need) => `erst ${have} von ${need} Tagen`,
    fieldClasses: { low_third: "unteres Drittel", typical: "üblich", top_10_percent: "obere 10 %" },
    since: (v) => `seit ${v}`,
    perDay: (v) => `${v} je Tag`,
    times: (n, m) => `7 Tage: ${n}-mal · Ø ${m} min`,
    // Run time per start of the last 7 days, under today's.
    runWeek: (v) => `7 Tage: Ø ${v} min`,
    // Spread 7 days (health_extra.spread_figure): heating on cold days.
    spreadCold: (v) => `Ø Heizbetrieb an Tagen unter ${v} °C`,
    spreadAll: (v) => `zu wenig kalte Tage · alle Tage ${v} K`,
    centsPerKwh: (v) => `${v} ct/kWh`,
    charges: (n, m) => `${n}× · Ø ${m} min`,
    withDhw: (v) => `mit Warmwasser ${v} %`,
    // Own electricity (PV, battery) per mode, attribute own_share_by_mode.
    ownShare: (parts) => `Eigenanteil ${parts}`,
    // Own and grid electricity of the period (kwh_own, kwh_from_grid).
    ownKwh: (own, grid, parts) => `eigen ${own} kWh · Netz ${grid} kWh${parts ? ` · Eigenanteil ${parts}` : ""}`,
    ownModes: { heating: "Heizen", dhw: "WW", cooling: "Kühlen" },
    previous: "Vorsaison",
    factorField: (lo, hi) => `Feldtest Nov–März ${lo}–${hi}`,
    factorFlowOnly: "ohne Rücklauf, eher zu hoch",
    factorBrine: "Quelle: Sole",
    factorWinter: "Winter",
    lowerFlow: "Heizkurve 2 K tiefer",
    lowerFlowValue: (kwh) => `≈ −${kwh} kWh`,
    lowerFlowEuro: (eur) => `≈ ${eur} € weniger`,
    dhwColder: "Warmwasser 2 K kälter",
    perYearFrom: (days) => `im Jahr, aus ${days} Tagen`,
    seasonSoFar: "Saison bisher",
    dutyChart: "Laufzeit Heizen je Außentemperatur",
    dutySeries: "Anteil der Zeit",
    dutyExpected: (v) => `erwartet unter ${v} °C`,
    dutyExpectedMeasured: (v) => `erwartet unter ${v} °C (gemessen)`,
    powerChart: "Heizleistung je Außentemperatur",
    powerDemand: "Bedarf",
    powerMin: "kleinste Leistung",
    powerMax: "größte Leistung",
    dutyReasons: {
      never_continuous: "läuft nirgends durch",
      too_few_hours: "noch zu wenige Stunden",
      no_short_runs: "keine Kurzläufe",
    },
    factorDays: (have, need) => `${have} von ${need} Heiztagen`,
    sameLastYear: "Vorjahr bis heute",
    curve: "AZ-Kennlinie Heizen",
    signature: "Energiesignatur",
    heatingCurve: "Heizkurve (gemessen)",
    curveDays: "Heiztage",
    curveNoVerdict: "Heiztage: noch kein Urteil",
    curveOutliers: "Ausreißer (nicht in der Geraden)",
    lineUncertain: (r2) => `Gerade (unsicher, R² ${r2})`,
    curveBands: {
      lower_possible: "Heiztage: Kurve könnte tiefer",
      fits: "Heiztage: passt",
      too_low: "Heiztage: zu tief",
    },
    current: "Laufende Saison",
    previousSeason: "Vorsaison",
    weeks: "Wochen",
    line: "Gerade",
    heat: "Wärme",
    electricity: "Strom",
    standby: "Stillstand",
    ratio: "AZ",
    noStatistics: "Noch keine Langzeitstatistik.",
    lastMonths: "letzte 12 Monate",
    outdoorMonth: "Außentemperatur (Ø, Min–Max)",
    season: "Saison",
    detail: {
      efficiency_drop: (a, n) => `AZ Heizen ${n(a.ratio_current, 2)}, erwartet ${n(a.ratio_expected, 2)}`,
      aux_mild_weather: (a, n) => `${n(a.aux_kwh_7d, 1)} kWh in 7 Tagen${a.aux_kwh_defrost_7d > 0 ? ` · beim Abtauen ${n(a.aux_kwh_defrost_7d, 1)} kWh` : ""}`,
      aux_dhw_charges: (a, n) => `${n(a.aux_share, 1)} % · ${n(a.aux_kwh, 2)} kWh in 30 Tagen${a.aux_kwh_defrost > 0 ? ` · beim Abtauen ${n(a.aux_kwh_defrost, 2)} kWh` : ""}`,
      dhw_efficiency_drop: (a, n) => `AZ ${n(a.ratio, 2)} statt ${n(a.previous_ratio, 2)}`,
      cycling_problem: (a, n) => `max. ${n(a.max_starts_per_hour, 0)} Starts/h · ${n(a.short_runs_24h, 0)} Kurzläufe`
        + (a.starts_per_day_limit ? ` · ${n(a.starts_24h, 0)} Starts in 24 h (Grenze ${n(a.starts_per_day_limit, 0)})` : ""),
      status_messages: (a, n) => (a.most_frequent
        ? `${a.most_frequent} ${n(a.most_frequent_count, 0)}× in 7 Tagen`
          + (a.entries_7d > a.most_frequent_count ? ` · Schutz/Störung zusammen ${n(a.entries_7d, 0)}×` : "")
        : "keine Schutz- oder Störmeldung in 7 Tagen"),
      pressure_drop: (a, n) => `${n(a.current_bar, 2)} bar in 7 Tagen`
        + (a.reference_bar != null ? `, höchster Wochenwert ${n(a.reference_bar, 2)} bar` : "")
        + ((a.triggers || []).includes("minimum") ? ` · unter ${n(a.min_bar, 2)} bar` : ""),
      // The band that decided: tiefer möglich / zu tief, with the widest valve.
      heating_curve_high: (a, n) => {
        const bands = a.bands || [];
        const b = bands.find((x) => x.verdict === "too_low") || bands.find((x) => x.verdict === "lower_possible");
        // A valve that never moves (a fixed value, e.g. a pre-setting): said.
        const fixed = (a.constant_valves || []).length ? ` · fester Ventilwert, zählt nicht: ${a.constant_valves.join(", ")}` : "";
        if (!b) return bands.length ? `Räume halten ihr Soll, Kurve passt${fixed}` : fixed.slice(3);
        const where = `bei ${n(b.outdoor, 0)} °C`;
        if (b.verdict === "too_low") {
          const who = b.cold_room || "ein Raum";
          return `${where} bleibt ${who} unter Soll – Durchfluss zum Raum (Abgleich) oder Kurve prüfen${fixed}`;
        }
        if (b.estimate_kelvin != null) return `${where} ca. ${n(b.estimate_kelvin, 1)} K tiefer möglich${fixed}`;
        // Without a valve opening the value is the heating share (hvac_action).
        const lead = b.lead_share ? "höchster Heizanteil" : "weitestes Ventil";
        return `${where} ${lead} ${b.lead_room} Ø ${n(b.lead_valve, 0)} % – tiefer möglich${fixed}`;
      },
    },
    fine: "In Ordnung",
    problem: "Auffällig",
    unknown: "Unbekannt",
    reasons: {
      not_analysed_yet: "Noch nicht ausgewertet",
      no_previous_season: "Noch keine Vorsaison",
      no_previous_year: "Noch kein Vorjahr",
      too_few_classes: "Zu wenig vergleichbares Wetter",
      too_few_days: "Zu wenige Tage",
      too_little_electricity: "Zu wenig Strom",
      too_few_charges: "Zu wenige Ladungen",
      outside_previous_range: "Vorlauf oder Wetter anders als Vorsaison",
      no_aux_counter: "Kein Heizstab-Zähler",
      no_outdoor_temp: "Keine Außentemperatur",
      too_few_weeks: "Zu wenige kalte Wochen",
      spread_too_small: "Zu wenig Temperaturspanne",
      too_few_frost_days: "Zu wenige Frosttage",
      slope_not_negative: "Kein Zusammenhang mit draußen",
      no_summer_days: "Noch keine Sommertage",
      heating_only: "Zähler nur Heizen",
      flow_needs_dhw_counter: "Braucht WW-Zähler oder Haken „Heizkreis“",
      no_recorder: "Recorder fehlt",
      gas_unit: "Einheit des Zählers",
      no_calorific_value: "Brennwert fehlt",
      too_few_periods: "Zu wenige Ablesungen",
      too_few_hours: "Zu wenig beobachtet",
      no_burner_time: "Brenner lief kaum",
    },
    editor: {
      device_id: "Wärmepumpe (Wärmewacht-Gerät)",
      device_boiler: "Heizung (Wärmewacht-Gerät)",
      device_any: "Wärmewacht-Gerät",
      title: "Überschrift (leer: Thema, nur ein Leerzeichen: keine)",
      sections: "Themen (leer: alle)",
      heat_power: "Wärmeleistung (optional)",
      electric_power: "Elektrische Leistung (optional)",
    },
  },
  en: {
    noDevice: "No Wärmewacht device found.",
    onlyBoiler: "This card shows heat pumps. For a gas or oil boiler there is the card “Wärmewacht gas and oil boiler”.",
    onlyPump: "This card shows a gas or oil boiler. For heat pumps there are the other Wärmewacht cards.",
    nothing: "No data for this card.",
    topics: {
      now: "Now",
      ratios: "Performance factors",
      health: "Health",
      cycling: "Cycling",
      dhw: "Hot water",
      costs: "Costs",
      hybrid: "Hybrid system",
      analysis: "Performance curve and heat load",
      months: "Heat and electricity per month",
      boiler: "Gas and oil boiler",
    },
    describe: {
      now: "Activity, compressor and temperatures of the heat pump.",
      ratios: "Performance factors today, month, season and total as a table.",
      health: "Findings of the health check with their figure.",
      cycling: "Starts, run times, defrosts and spread.",
      dhw: "Last hot water charge and the charges of the last 30 days.",
      costs: "Electricity cost, heat cost and savings against the old boiler.",
      hybrid: "Heat pump share and boiler heat (hybrid system).",
      analysis: "Performance curve, energy signature and heat load.",
      months: "Heat and electricity per month with performance factor and outdoor temperature, from the long-term statistics.",
      boiler: "Heat load, heating limit, energy signature and costs of a gas or oil boiler before the switch.",
      all: "All topics in one card.",
    },
    periods: { today: "Today", month: "Month", season: "Season", total: "Total" },
    scopes: { heating: "Heating", dhw: "Hot water", combined: "both", cooling: "Cooling" },
    checks: {
      efficiency_drop: "Efficiency",
      aux_mild_weather: "Backup heater on mild days",
      aux_dhw_charges: "Backup heater for hot water",
      dhw_efficiency_drop: "Hot water against last year",
      cycling_problem: "Cycling",
      status_messages: "Status messages",
      pressure_drop: "System pressure",
      heating_curve_high: "Heating curve",
    },
    tiles: {
      activity: "Activity",
      compressor: "Compressor",
      outdoor_temp: "Outdoor",
      flow_temp: "Flow",
      return_temp: "Return",
      dhw_temp: "Storage",
      heat_power: "Heat",
      electric_power: "Electricity",
      starts_today: "Starts today",
      runtime_today: "Run time today",
      run_minutes_today: "Run time per start today",
      shortest_pause_today: "Shortest pause today",
      short_runs_today: "Short runs today",
      defrosts_today: "Defrosts today",
      spread_7d: "Spread 7 days",
      starts_season: "Starts season",
      continuous_below: "Runs continuously below",
      short_runs_from: "Short runs from",
      starts_per_year: "Starts per year",
      run_minutes_week: "Run/start 7 days",
      standby_power_7d: "Standby 7 days",
      ratio_dhw_last_charge: "Last charge",
      ratio_dhw_charges_30d: "Charges 30 days",
      cost_today: "Electricity today",
      cost_yesterday: "Electricity yesterday",
      cost_month: "Electricity month",
      cost_season: "Electricity season",
      heat_cost_season: "Heat cost/kWh season",
      gas_savings_season: "Savings vs. boiler season",
      heat_pump_share_month: "Heat pump share month",
      heat_pump_share_season: "Heat pump share season",
      boiler_heat_heating: "Boiler heating",
      boiler_heat_dhw: "Boiler hot water",
      heat_load_per_kelvin: "Heat load per kelvin",
      heat_load_design: "Design heat load",
      heating_limit: "Heating limit",
      heat_per_degree_day_season: "Heat per degree day",
      flow_at_zero: "Flow at 0 °C",
      oversize_factor: "Power/heat load",
      efficiency_factor: "Carnot efficiency",
      gas_heat_load_per_kelvin: "Heat load per kelvin",
      gas_heat_load_design: "Design heat load",
      gas_heating_limit: "Heating limit",
      gas_heat_per_degree_day: "Heat per degree day",
      gas_flow_at_zero: "Flow at 0 °C",
      gas_flow_at_design: "Flow at design temp.",
      gas_dhw_share: "Hot water share",
      gas_consumption_year: "Gas 365 days",
      oil_consumption_year: "Heating oil 365 days",
      gas_cost_year: "Gas cost",
      oil_cost_year: "Oil cost",
      gas_burner_starts_per_day: "Starts per day",
      gas_burner_hours_per_day: "Run time per day",
      gas_burner_minutes_per_start: "Run time per start",
      gas_burner_starts_per_hour: "Starts per hour",
    },
    // Tooltips (title) of the tiles and the ratio table, one sentence each.
    hints: {
      activity: "What the heat pump is doing now, and since when.",
      compressor: "Whether the compressor is running now.",
      heat_power: "Heat output of the heat pump right now.",
      electric_power: "Electrical power the heat pump draws right now.",
      outdoor_temp: "Outdoor temperature Wärmewacht calculates with.",
      flow_temp: "Temperature at the heat pump's outlet.",
      return_temp: "Temperature at the heat pump's inlet.",
      dhw_temp: "Temperature in the hot water tank.",
      cost_today: "All electricity of the heat pump today times the price, with standby and backup heater. \"own\": electricity from PV or battery; the running hour counts as grid electricity until Home Assistant has written it to the statistics.",
      cost_yesterday: "All electricity of the heat pump yesterday times the price, with standby and backup heater. \"own\": electricity from PV or battery. \"own share heating 8 %\": 8 % of the heating electricity came from PV or battery.",
      cost_month: "All electricity of the heat pump times the price, with standby and backup heater. \"own\": electricity from PV or battery. \"own share heating 8 %\": 8 % of the heating electricity came from PV or battery.",
      cost_season: "All electricity of the heat pump times the price, with standby and backup heater. \"own\": electricity from PV or battery. \"own share heating 8 %\": 8 % of the heating electricity came from PV or battery.",
      heat_cost_season: "What one kWh of heat for heating and hot water cost this season.",
      gas_savings_season: "How much more the same heat would have cost with the old gas or oil boiler.",
      starts_today: "How often the compressor started today.",
      runtime_today: "How long the compressor ran today.",
      run_minutes_today: "Mean length of the runs that ended today. Long runs are good.",
      shortest_pause_today: "Shortest time today between the end of a run and the next start.",
      short_runs_today: "Runs today below the short run limit (setting, default 10 min). Many of them wear the compressor.",
      defrosts_today: "How often the outdoor unit defrosted today. Normal in frost and humid air.",
      spread_7d: "Flow minus return while heating on cold days. In the field test mostly 3–10 K; hydraulics and sensor position shape the value.",
      starts_per_year: "Starts of the last 12 months, otherwise projected, placed in the Fraunhofer field test.",
      starts_season: "Starts since the season began, from the heat pump's counter.",
      standby_power_7d: "Mean power while the compressor stands still (controller, pumps, crankcase heater).",
      continuous_below: "Below this outdoor temperature the compressor runs almost without a pause while heating.",
      short_runs_from: "From this outdoor temperature on the runs are shorter than the short run limit on average.",
      ratio_dhw_last_charge: "COP of the last finished hot water charge: heat over electricity, with backup heater.",
      ratio_dhw_charges_30d: "COP of all normal charges of the last 30 days, without disinfection.",
      dhw_colder_saving: "Electricity a year a tank 2 K cooler would save.",
      heat_load_per_kelvin: "How much heat the house needs per degree of difference between inside and outside.",
      heat_load_design: "Heating power the house needs at the design outdoor temperature.",
      heating_limit: "Above this outdoor temperature the house no longer needs heating.",
      heat_per_degree_day_season: "Heating heat per degree day, to compare seasons despite different weather.",
      flow_at_zero: "The measured heating curve as one figure: the flow temperature on a day at 0 °C. Lower is more efficient.",
      oversize_factor: "Heating power from the data sheet over the heat load. Field test mean 1.5; much more means rather cycling.",
      efficiency_factor: "How close the heat pump gets to the physically best possible COP. Weather and heating curve drop out.",
      lower_flow_saving: "Electricity a flow temperature 2 K lower would have saved this season. Whether the rooms would stay warm enough shows \"Check the heating curve\".",
      heat_pump_share_month: "Share of the heating heat the heat pump delivered instead of the boiler.",
      heat_pump_share_season: "Share of the heating heat the heat pump delivered instead of the boiler.",
      boiler_heat_heating: "Heat the boiler delivered according to its own meter.",
      boiler_heat_dhw: "Heat the boiler delivered according to its own meter.",
      gas_heat_load_per_kelvin: "How much heat the house needs per degree of difference between inside and outside, from the consumption.",
      gas_heat_load_design: "Heating power the house needs at the design outdoor temperature, from the consumption.",
      gas_heating_limit: "Above this outdoor temperature the house no longer needs heating.",
      gas_heat_per_degree_day: "Heating heat per degree day, to compare years despite different weather.",
      gas_flow_at_zero: "The flow temperature the boiler runs on a day at 0 °C. A heat pump would have to deliver at most that.",
      gas_flow_at_design: "The same flow temperature, extended to the design outdoor temperature.",
      gas_dhw_share: "Share of the gas or oil that goes into hot water.",
      gas_consumption_year: "Consumption of the last 365 days.",
      oil_consumption_year: "Consumption of the last 365 days.",
      gas_cost_year: "Cost of the last 365 days, with the standing charge.",
      oil_cost_year: "Cost of the last 365 days, with the standing charge.",
      gas_burner_starts_per_day: "How often the burner starts a day, for heating and hot water; mean of the last 7 days.",
      gas_burner_hours_per_day: "How long the burner runs a day; mean of the last 7 days.",
      gas_burner_minutes_per_start: "How long the burner runs per start, last 7 days. Short runs mean: the boiler cycles.",
      gas_burner_starts_per_hour: "Starts per hour of burner run time, last 7 days. On mild days every boiler cycles whose smallest output is above the demand – the table below shows it by outdoor temperature.",
      scope_heating: "Heat for heating over the electricity for it, without standby.",
      scope_dhw: "Heat for hot water over the electricity for it, without standby.",
      scope_combined: "Heating and hot water together, with the standby electricity – hence below both single values.",
      scope_cooling: "EER cooling: heat removed over electricity. Never counts towards the COP.",
      period_today: "Since midnight; swings a lot.",
      period_month: "Since the month began.",
      period_season: "Since the season began (setting, default 1 July).",
      period_total: "Since there is data.",
    },
    progress: {
      weeks: (have, need) => `${have} of ${need} weeks`,
      spread: (have, need) => `spread ${have} of ${need} K`,
      frost_days: (have, need) => `${have} of ${need} frost days`,
    },
    preliminaryLine: "Line (preliminary)",
    preliminaryValue: (v) => `preliminary ${v}`,
    litres: (v) => `${v} litres`,
    days: (n) => `only ${n} days`,
    burnerRecent: "Burner (last 7 days)",
    burnerBands: "Burner by outdoor temperature (daily mean, last 365 days)",
    burnerHead: { outdoor: "Outdoor", days: "Days", starts_per_day: "Starts/day", minutes_per_start: "min/start", starts_per_burner_hour: "Starts/h", hours_per_day: "h/day" },
    bandBelow: (v) => `below ${v} °C`,
    bandFrom: (v) => `from ${v} °C`,
    band: (a, b) => `${a} to ${b} °C`,
    projected: (days, cls) => `${days} days × 365, rough${cls ? ` · field test: ${cls}` : ""}`,
    projectedHeatingDays: (days, cls) => `projected with ${days} heating days${cls ? ` · field test: ${cls}` : ""}`,
    lastTwelveMonths: (cls) => `last 12 months${cls ? ` · field test: ${cls}` : ""}`,
    projectionDays: (have, need) => `only ${have} of ${need} days`,
    fieldClasses: { low_third: "lowest third", typical: "typical", top_10_percent: "top 10 %" },
    since: (v) => `since ${v}`,
    perDay: (v) => `${v} per day`,
    times: (n, m) => `7 days: ${n} times · mean ${m} min`,
    runWeek: (v) => `7 days: mean ${v} min`,
    spreadCold: (v) => `mean while heating on days below ${v} °C`,
    spreadAll: (v) => `too few cold days · all days ${v} K`,
    centsPerKwh: (v) => `${v} ct/kWh`,
    charges: (n, m) => `${n}× · mean ${m} min`,
    withDhw: (v) => `with hot water ${v} %`,
    ownShare: (parts) => `own share ${parts}`,
    ownKwh: (own, grid, parts) => `own ${own} kWh · grid ${grid} kWh${parts ? ` · own share ${parts}` : ""}`,
    ownModes: { heating: "heating", dhw: "DHW", cooling: "cooling" },
    previous: "previous season",
    factorField: (lo, hi) => `field test Nov–Mar ${lo}–${hi}`,
    factorFlowOnly: "without return, rather too high",
    factorBrine: "source: brine",
    factorWinter: "winter",
    lowerFlow: "Heating curve 2 K lower",
    lowerFlowValue: (kwh) => `≈ −${kwh} kWh`,
    lowerFlowEuro: (eur) => `≈ ${eur} € less`,
    dhwColder: "Hot water 2 K colder",
    perYearFrom: (days) => `a year, from ${days} days`,
    seasonSoFar: "season so far",
    dutyChart: "Heating run time per outdoor temperature",
    dutySeries: "Share of the time",
    dutyExpected: (v) => `expected below ${v} °C`,
    dutyExpectedMeasured: (v) => `expected below ${v} °C (measured)`,
    powerChart: "Heating power per outdoor temperature",
    powerDemand: "Demand",
    powerMin: "Smallest power",
    powerMax: "Largest power",
    dutyReasons: {
      never_continuous: "never runs continuously",
      too_few_hours: "too few hours yet",
      no_short_runs: "no short runs",
    },
    factorDays: (have, need) => `${have} of ${need} heating days`,
    sameLastYear: "last year to date",
    curve: "Performance curve heating",
    signature: "Energy signature",
    heatingCurve: "Heating curve (measured)",
    curveDays: "Heating days",
    curveNoVerdict: "Heating days: no verdict yet",
    curveOutliers: "Outliers (not in the line)",
    lineUncertain: (r2) => `Line (uncertain, R² ${r2})`,
    curveBands: {
      lower_possible: "Heating days: curve could be lower",
      fits: "Heating days: fits",
      too_low: "Heating days: too low",
    },
    current: "Current season",
    previousSeason: "Previous season",
    weeks: "Weeks",
    line: "Line",
    heat: "Heat",
    electricity: "Electricity",
    standby: "Standby",
    ratio: "COP",
    noStatistics: "No long-term statistics yet.",
    lastMonths: "last 12 months",
    outdoorMonth: "Outdoor temperature (mean, min–max)",
    season: "Season",
    detail: {
      efficiency_drop: (a, n) => `COP heating ${n(a.ratio_current, 2)}, expected ${n(a.ratio_expected, 2)}`,
      aux_mild_weather: (a, n) => `${n(a.aux_kwh_7d, 1)} kWh in 7 days${a.aux_kwh_defrost_7d > 0 ? ` · in defrosts ${n(a.aux_kwh_defrost_7d, 1)} kWh` : ""}`,
      aux_dhw_charges: (a, n) => `${n(a.aux_share, 1)} % · ${n(a.aux_kwh, 2)} kWh in 30 days${a.aux_kwh_defrost > 0 ? ` · in defrosts ${n(a.aux_kwh_defrost, 2)} kWh` : ""}`,
      dhw_efficiency_drop: (a, n) => `COP ${n(a.ratio, 2)} instead of ${n(a.previous_ratio, 2)}`,
      status_messages: (a, n) => (a.most_frequent
        ? `${a.most_frequent} ${n(a.most_frequent_count, 0)}× in 7 days`
          + (a.entries_7d > a.most_frequent_count ? ` · protection/fault ${n(a.entries_7d, 0)}× in all` : "")
        : "no protection or fault message in 7 days"),
      pressure_drop: (a, n) => `${n(a.current_bar, 2)} bar in 7 days`
        + (a.reference_bar != null ? `, highest week ${n(a.reference_bar, 2)} bar` : "")
        + ((a.triggers || []).includes("minimum") ? ` · below ${n(a.min_bar, 2)} bar` : ""),
      heating_curve_high: (a, n) => {
        const bands = a.bands || [];
        const b = bands.find((x) => x.verdict === "too_low") || bands.find((x) => x.verdict === "lower_possible");
        const fixed = (a.constant_valves || []).length ? ` · fixed valve value, not counted: ${a.constant_valves.join(", ")}` : "";
        if (!b) return bands.length ? `Rooms hold their setpoint, curve fits${fixed}` : fixed.slice(3);
        const where = `at ${n(b.outdoor, 0)} °C`;
        if (b.verdict === "too_low") {
          const who = b.cold_room || "a room";
          return `${where} ${who} stays below setpoint – check flow to the room (balancing) or curve${fixed}`;
        }
        if (b.estimate_kelvin != null) return `${where} about ${n(b.estimate_kelvin, 1)} K lower possible${fixed}`;
        const lead = b.lead_share ? "highest heating share" : "widest valve";
        return `${where} ${lead} ${b.lead_room} avg ${n(b.lead_valve, 0)} % – lower possible${fixed}`;
      },
      cycling_problem: (a, n) => `max. ${n(a.max_starts_per_hour, 0)} starts/h · ${n(a.short_runs_24h, 0)} short runs`
        + (a.starts_per_day_limit ? ` · ${n(a.starts_24h, 0)} starts in 24 h (limit ${n(a.starts_per_day_limit, 0)})` : ""),
    },
    fine: "Fine",
    problem: "Conspicuous",
    unknown: "Unknown",
    reasons: {
      not_analysed_yet: "Not analysed yet",
      no_previous_season: "No previous season yet",
      no_previous_year: "No previous year yet",
      too_few_classes: "Too little comparable weather",
      too_few_days: "Too few days",
      too_little_electricity: "Too little electricity",
      too_few_charges: "Too few charges",
      outside_previous_range: "Flow or weather unlike the previous season",
      no_aux_counter: "No backup heater meter",
      no_outdoor_temp: "No outdoor temperature",
      too_few_weeks: "Too few cold weeks",
      spread_too_small: "Too little temperature spread",
      too_few_frost_days: "Too few frost days",
      slope_not_negative: "No link to the outdoor temperature",
      no_summer_days: "No summer days yet",
      heating_only: "Heating-only meter",
      flow_needs_dhw_counter: "Needs a hot water meter or the “heating circuit” box",
      no_recorder: "No recorder",
      gas_unit: "Unit of the meter",
      no_calorific_value: "Calorific value missing",
      too_few_periods: "Too few readings",
      too_few_hours: "Too little observed",
      no_burner_time: "Burner hardly ran",
    },
    editor: {
      device_id: "Heat pump (Wärmewacht device)",
      device_boiler: "Boiler (Wärmewacht device)",
      device_any: "Wärmewacht device",
      title: "Heading (empty: topic, a single space: none)",
      sections: "Topics (empty: all)",
      heat_power: "Heat power (optional)",
      electric_power: "Electric power (optional)",
    },
  },
};

const CHECKS = ["efficiency_drop", "aux_mild_weather", "aux_dhw_charges", "dhw_efficiency_drop", "cycling_problem",
  "status_messages", "pressure_drop", "heating_curve_high"];
// Backup heater checks (binary_sensor.AUX_CHECKS).
const AUX_CHECKS = new Set(["aux_mild_weather", "aux_dhw_charges"]);
const RATIO_SCOPES = ["heating", "dhw", "combined", "cooling"];
const RATIO_PERIODS = ["today", "month", "season", "total"];
const ICONS = {
  now: "mdi:heat-pump",
  ratios: "mdi:speedometer",
  health: "mdi:stethoscope",
  cycling: "mdi:sync",
  dhw: "mdi:water-boiler",
  costs: "mdi:currency-eur",
  hybrid: "mdi:fire",
  analysis: "mdi:chart-bell-curve-cumulative",
  months: "mdi:chart-bar",
  boiler: "mdi:radiator",
};
const COLORS = {
  current: "#DE5E32",
  previous: "#2F6FB0",
  heat: "#DE5E32",
  heatDhw: "#F2A383",
  elec: "#2F6FB0",
  elecDhw: "#8DB3DD",
  standby: "#9AA0A6",
  outdoor: "#D9A400",
  // Days left out of the measured heating curve's line (heating_curve.py).
  outlier: "rgba(154, 160, 166, 0.35)",
  // Verdict of the heating curve check per band (rooms.py).
  lower_possible: "#3C9A5F",
  fits: "#2F6FB0",
  too_low: "#C0392B",
};
// Below this R² the measured heating curve's line is marked uncertain.
const CURVE_R2_SURE = 0.3;
// Bands of the heating curve check (rooms.py BANDS): [low, high).
const CURVE_BANDS = { below_0: [-50, 0], "0_5": [0, 5], "5_10": [5, 10], "10_20": [10, 20] };
// Own energy sensors for the months (translation keys).
const MONTH_KEYS = ["heat_heating", "heat_dhw", "electricity_heating", "electricity_dhw", "standby"];
// Sensors of the season whose attribute period_start says where it began
// (the season start month is an option of the entry).
const SEASON_KEYS = ["ratio_combined_season", "ratio_heating_season", "ratio_dhw_season", "cost_season", "heat_cost_season"];

const STYLE = `
  :host { display: block; }
  ha-card { padding: 16px; height: 100%; box-sizing: border-box; }
  .head { display: flex; align-items: center; gap: 8px; margin: 0 0 12px; font-size: 16px; font-weight: 500;
    color: var(--primary-text-color); }
  .head ha-icon { --mdc-icon-size: 20px; color: var(--secondary-text-color); }
  .head ha-icon.on, .tile.on .value { color: var(--primary-color); }
  .head .device { margin-left: auto; font-size: 12px; font-weight: 400; color: var(--secondary-text-color); }
  section + section { margin-top: 16px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 8px; }
  .tile { border: 1px solid var(--divider-color); border-radius: 12px; padding: 8px 12px; cursor: pointer; min-width: 0; }
  .tile:hover, .row:hover, td.link:hover, .chart:hover { background: var(--secondary-background-color); }
  .tile .label { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden;
    text-overflow: ellipsis; }
  .tile .value { font-size: 16px; font-weight: 500; color: var(--primary-text-color); white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; }
  .tile .extra { font-size: 12px; color: var(--secondary-text-color); }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { padding: 6px 4px; text-align: right; border-bottom: 1px solid var(--divider-color); color: var(--primary-text-color); }
  th { font-weight: 500; color: var(--secondary-text-color); }
  th:first-child, td:first-child { text-align: left; }
  td.link { cursor: pointer; }
  .wrap { overflow-x: auto; }
  .row { display: flex; align-items: center; gap: 12px; padding: 6px 4px; border-radius: 8px; cursor: pointer; }
  .dot { flex: none; width: 12px; height: 12px; border-radius: 50%; background: var(--disabled-color, #bdbdbd); }
  .dot.ok { background: var(--success-color, #43a047); }
  .dot.problem { background: var(--error-color, #db4437); }
  .row .name { font-weight: 500; color: var(--primary-text-color); }
  .row .text { font-size: 13px; color: var(--secondary-text-color); }
  .chart { border-radius: 8px; cursor: pointer; min-width: 0; }
  .charts { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
  .charts + .grid { margin-top: 16px; }
  .chart svg { max-width: 560px; margin: 0 auto; }
  .chart.months svg { max-width: 900px; }
  .chart .caption { font-size: 13px; font-weight: 500; color: var(--primary-text-color); margin-bottom: 4px; }
  svg { width: 100%; height: auto; display: block; overflow: visible; }
  svg text { font-size: 10px; fill: var(--secondary-text-color); }
  svg .axis { stroke: var(--divider-color); stroke-width: 1; }
  svg .season { stroke: var(--secondary-text-color); stroke-width: 1; }
  svg rect.before { opacity: 0.4; }
  svg .temp-band { fill: var(--c); opacity: 0.15; }
  svg .hit { fill: transparent; }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; font-size: 12px; color: var(--secondary-text-color); margin-top: 4px; }
  .legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%;
    margin-right: 4px; vertical-align: -1px; background: var(--c); }
  .legend span.ring::before { background: none; box-sizing: border-box; border: 2px solid var(--c); }
  svg text.tag { font-weight: 500; }
  .empty { color: var(--secondary-text-color); font-size: 14px; }
  .block { margin-top: 16px; }
  .block .caption { font-size: 13px; font-weight: 500; color: var(--primary-text-color); margin-bottom: 4px; }
`;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

/** A round axis step (1, 2 or 5 times a power of ten) of at least `raw`. */
function niceStep(raw) {
  const p = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * p).find((s) => s >= raw - 1e-9);
}

/** Decimals that show an axis step exactly. */
function stepDigits(step) {
  return Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
}

// {pump: {device id: {translation key: entity id}}, boiler: {…}}: Wärmewacht's
// heat pumps and its gas or oil boiler entries, computed once per registry
// object.
const INDEX = new WeakMap();
const HEAT_PUMP_KEY = /^(ratio_|starts_|heat_heating$|electricity_heating$)/;
const BOILER_KEY = /^(gas|oil)_consumption_year$/;
// Burner figures of a boiler (gas_sensor.BURNER_DESCRIPTIONS) and the columns
// of their table per outdoor band (field of by_outdoor, digits).
const BURNER_KEYS = ["gas_burner_starts_per_day", "gas_burner_hours_per_day", "gas_burner_minutes_per_start", "gas_burner_starts_per_hour"];
const BURNER_COLUMNS = [["starts_per_day", 1], ["hours_per_day", 1], ["minutes_per_start", 0], ["starts_per_burner_hour", 1]];
function index(hass) {
  const entities = hass.entities || {};
  let found = INDEX.get(entities);
  if (!found) {
    const byDevice = {};
    for (const entry of Object.values(entities)) {
      if (entry.platform === DOMAIN && entry.device_id && entry.translation_key) {
        (byDevice[entry.device_id] ||= {})[entry.translation_key] = entry.entity_id;
      }
    }
    found = { pump: {}, boiler: {} };
    for (const [deviceId, keys] of Object.entries(byDevice)) {
      const names = Object.keys(keys);
      if (names.some((k) => HEAT_PUMP_KEY.test(k))) found.pump[deviceId] = keys;
      else if (names.some((k) => BOILER_KEY.test(k))) found.boiler[deviceId] = keys;
    }
    INDEX.set(entities, found);
  }
  return found;
}

/** Entities of one Wärmewacht device: {translation key: entity id}. */
function deviceEntities(hass, deviceId) {
  const found = index(hass);
  return found.pump[deviceId] || found.boiler[deviceId] || {};
}

/** "pump", "boiler" or undefined (no Wärmewacht device, or still starting). */
function deviceKind(hass, deviceId) {
  const found = index(hass);
  return found.pump[deviceId] ? "pump" : found.boiler[deviceId] ? "boiler" : undefined;
}

function wwDevices(hass, kind = "pump") {
  return Object.keys(index(hass)[kind]);
}

/** The kind of device a topic is for. */
function topicKind(topic) {
  return topic === "boiler" ? "boiler" : "pump";
}

// Cards on the page: re-rendered when data they wait for arrive.
const CARDS = new Set();
// The month chart is drawn in the card's width (up to CHART_WIDTH), so its
// labels stay readable on a phone instead of shrinking with the picture.
const CHART_WIDTH = 560;
const CHART_MIN_WIDTH = 280;
function renderAll() {
  for (const card of CARDS) {
    card._states = null;
    card._render();
  }
}

// Source entities per device (activity, temperatures). Asked again after
// RETRY_MS on an error (entry still starting) and when the registry changes.
const SOURCES = new Map();
const RETRY_MS = 30000;
function sources(hass, deviceId) {
  const known = SOURCES.get(deviceId);
  const fresh = known && known.entities === hass.entities && (known.value || Date.now() - known.at < RETRY_MS);
  if (!fresh && !known?.loading) {
    SOURCES.set(deviceId, { loading: true, value: known?.value, entities: hass.entities, at: Date.now() });
    hass.callWS({ type: "waermewacht/sources", device_id: deviceId })
      .then((result) => SOURCES.set(deviceId, { value: result.entities || {}, entities: hass.entities, at: Date.now() }))
      .catch(() => SOURCES.set(deviceId, { value: null, entities: hass.entities, at: Date.now() }))
      .finally(renderAll);
  }
  return SOURCES.get(deviceId)?.value;
}

class WaermewachtCard extends HTMLElement {
  connectedCallback() {
    CARDS.add(this);
    this._resize ||= new ResizeObserver(() => {
      if (this._drawnWidth !== undefined && this._chartWidth() !== this._drawnWidth) {
        this._states = null;
        this._render();
      }
    });
    this._resize.observe(this);
  }

  disconnectedCallback() {
    CARDS.delete(this);
    this._resize?.disconnect();
  }

  /** Width to draw the month chart in: the card's inner width, rounded. */
  _chartWidth() {
    const inner = this.clientWidth - 32; // ha-card padding
    if (!(inner > 0)) return CHART_WIDTH;
    return Math.max(CHART_MIN_WIDTH, Math.min(CHART_WIDTH, Math.round(inner / 10) * 10));
  }

  /** The one topic of a topic card (subclass); null for the card with all. */
  _fixedTopic() {
    return null;
  }

  /** The kind of device this card shows: a topic card its topic's, the card
   * with all topics the chosen device's (else heat pumps, if there are). */
  _kind() {
    const topic = this._fixedTopic();
    if (topic) return topicKind(topic);
    if (!this._hass) return "pump";
    const chosen = this._config?.device_id && deviceKind(this._hass, this._config.device_id);
    if (chosen) return chosen;
    return wwDevices(this._hass, "pump").length || !wwDevices(this._hass, "boiler").length ? "pump" : "boiler";
  }

  /** The topics of this card: a topic card its one, the card with all the
   * chosen ones (or all) for its kind of device. */
  _topics() {
    const topic = this._fixedTopic();
    if (topic) return [topic];
    const wanted = this._config?.sections;
    const chosen = Array.isArray(wanted) && wanted.length ? wanted.filter((s) => TOPICS.includes(s)) : TOPICS;
    const kind = this._kind();
    return chosen.filter((s) => topicKind(s) === kind);
  }

  setConfig(config) {
    if (config.sections !== undefined && !Array.isArray(config.sections)) {
      throw new Error("sections must be a list");
    }
    this._config = { ...config };
    this._states = null;
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    // Render only when one of the card's entities (state objects are
    // replaced on every change) or the language changed.
    const ids = this._watched();
    const states = ids.map((id) => hass.states[id]);
    if (this._states && states.length === this._states.length && states.every((s, i) => s === this._states[i])
      && this._lang === hass.locale?.language) {
      return;
    }
    this._states = states;
    this._lang = hass.locale?.language;
    this._render();
  }

  getCardSize() {
    return 4 * Math.max(1, this._topics().length);
  }

  getGridOptions() {
    // Sections view: 12 columns are the section's full width (a section is
    // one column of the view; analysis and months like more room).
    return { columns: "full", min_columns: 6 };
  }

  static getConfigElement() {
    return document.createElement("waermewacht-card-editor");
  }

  static getStubConfig(hass) {
    const devices = [...wwDevices(hass, "pump"), ...wwDevices(hass, "boiler")];
    return devices.length > 1 ? { device_id: devices[0] } : {};
  }

  _deviceId() {
    return this._config?.device_id || wwDevices(this._hass, this._kind())[0];
  }

  _watched() {
    if (!this._hass || !this._config) return [];
    const deviceId = this._deviceId();
    if (!deviceId) return [];
    const ids = Object.values(deviceEntities(this._hass, deviceId));
    if (this._topics().includes("now")) {
      ids.push(...Object.values(SOURCES.get(deviceId)?.value || {}));
      for (const key of ["heat_power", "electric_power"]) if (this._config[key]) ids.push(this._config[key]);
    }
    return ids;
  }

  _t() {
    const lang = (this._hass?.locale?.language || this._hass?.language || "en").slice(0, 2);
    return TEXT[lang] || TEXT.en;
  }

  /** Locale for numbers as the user's number format says (HA's mapping). */
  _numberLocale() {
    const locale = this._hass?.locale || {};
    return {
      comma_decimal: ["en-US", "en"],
      decimal_comma: ["de", "es", "it"],
      space_comma: ["fr", "sv", "cs"],
      system: undefined,
    }[locale.number_format] ?? locale.language ?? "en";
  }

  _num(value, digits) {
    if (value === null || value === undefined || value === "" || Number.isNaN(Number(value))) return "–";
    // Rounded to zero shows "0", not "-0" (e.g. "expected below -0 °C").
    const number = Math.abs(Number(value)) < 0.5 * 10 ** -digits ? 0 : Number(value);
    return new Intl.NumberFormat(this._numberLocale(), { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(number);
  }

  /** "14:05", or with the day when it was not today. */
  _when(iso) {
    const date = new Date(iso);
    const locale = this._hass.locale || {};
    const options = { hour: "2-digit", minute: "2-digit", timeZone: this._timeZone() };
    if (locale.time_format === "12") options.hour12 = true;
    if (locale.time_format === "24") options.hour12 = false;
    const day = (d) => d.toLocaleDateString("en-CA", { timeZone: this._timeZone() });
    if (day(date) !== day(new Date())) Object.assign(options, { day: "numeric", month: "short" });
    return date.toLocaleString(locale.language || "en", options);
  }

  /** Time zone for dates: the server's unless the user chose the local one. */
  _timeZone() {
    return this._hass?.locale?.time_zone === "local" ? undefined : this._hass?.config?.time_zone;
  }

  _stateOf(entityId) {
    return entityId ? this._hass.states[entityId] : undefined;
  }

  _state(key) {
    return this._stateOf(this._entities[key]);
  }

  _format(state) {
    if (!state || state.state === "unavailable" || state.state === "unknown") return "–";
    return this._hass.formatEntityState ? this._hass.formatEntityState(state)
      : `${state.state} ${state.attributes.unit_of_measurement || ""}`.trim();
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (event) => {
        const target = event.composedPath().find((el) => el.dataset && el.dataset.entity);
        if (target) {
          this.dispatchEvent(new CustomEvent("hass-more-info", {
            detail: { entityId: target.dataset.entity }, bubbles: true, composed: true,
          }));
        }
      });
    }
    const t = this._t();
    const deviceId = this._deviceId();
    const kind = this._kind();
    const actual = deviceId ? deviceKind(this._hass, deviceId) : undefined;
    this._entities = actual === kind ? deviceEntities(this._hass, deviceId) : {};
    const topics = this._topics();
    let body;
    if (!Object.keys(this._entities).length) {
      // The other kind of device chosen, or only that kind there: say which
      // card fits instead of "no device".
      const other = kind === "pump" ? "boiler" : "pump";
      const hint = actual === other || (!actual && !this._config.device_id && wwDevices(this._hass, other).length);
      const text = !hint ? t.noDevice : kind === "pump" ? t.onlyBoiler : t.onlyPump;
      body = `<div class="empty">${escapeHtml(text)}</div>`;
    } else {
      const single = topics.length === 1;
      body = topics
        .map((topic) => {
          const inner = this[`_${topic}`](t, deviceId);
          if (!inner) return "";
          return single ? inner : `<section>${this._heading(t, topic, false)}${inner}</section>`;
        })
        .filter(Boolean)
        .join("") || `<div class="empty">${escapeHtml(t.nothing)}</div>`;
      if (single) body = this._heading(t, topics[0], true) + body;
    }
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;
  }

  _heading(t, topic, card) {
    const title = this._config.title === undefined ? undefined : String(this._config.title);
    if (card && title !== undefined && title.trim() === "" && title !== "") return "";
    const text = card && title ? title : t.topics[topic];
    let device = "";
    // The device only where it is not clear: several heat pumps and none
    // chosen, or asked for (show_device).
    if (card && (this._config.show_device || (!this._config.device_id && wwDevices(this._hass, this._kind()).length > 1))) {
      const entry = this._hass.devices?.[this._deviceId()];
      device = `<span class="device">${escapeHtml(entry?.name_by_user || entry?.name || "")}</span>`;
    }
    // "Now" in the accent colour while the compressor runs (simon42 95035 #229).
    const on = topic === "now" && this._running(sources(this._hass, this._deviceId())) ? ' class="on"' : "";
    return `<div class="head"><ha-icon icon="${ICONS[topic]}"${on}></ha-icon>${escapeHtml(text)}${device}</div>`;
  }

  /** Compressor running: "on", or a number above 0 (speed, frequency,
   * modulation), as the integration reads it. */
  _running(src) {
    const state = this._stateOf(src?.compressor);
    if (!state) return false;
    if (state.state === "on") return true;
    const value = Number(state.state);
    return Number.isFinite(value) && value > 0;
  }

  _tile(entityId, label, extra = "", value = undefined, on = false, hint = "") {
    const state = this._stateOf(entityId);
    if (!state) return "";
    // The tooltip: only on hover, so the label alone must already be clear.
    const title = hint ? ` title="${escapeHtml(hint)}"` : "";
    return `<div class="tile${on ? " on" : ""}" data-entity="${escapeHtml(entityId)}"${title}><div class="label">${escapeHtml(label)}</div>`
      + `<div class="value">${escapeHtml(value ?? this._format(state))}</div>`
      + `${extra ? `<div class="extra">${escapeHtml(extra)}</div>` : ""}</div>`;
  }

  _own(key, label, extra = "") {
    return this._tile(this._entities[key], label, extra, undefined, false, this._hint(key));
  }

  /** Tooltip of a tile or table head (TEXT.*.hints), "" without one. */
  _hint(key) {
    return this._t().hints?.[key] || "";
  }

  /** "last year to date 2.31 (−7 %)": the previous season up to the same
   * day; empty without it (then the whole previous season is shown). */
  _sameLastYear(t, attributes) {
    const value = attributes.previous_same_period;
    if (value === undefined || value === null) return "";
    const change = attributes.change_percent;
    const percent = change === undefined || change === null
      ? ""
      : ` (${change > 0 ? "+" : change < 0 ? "−" : "±"}${this._num(Math.abs(change), 0)} %)`;
    return `${t.sameLastYear} ${this._num(value, 2)}${percent}`;
  }

  _grid(tiles) {
    const shown = tiles.filter(Boolean);
    return shown.length ? `<div class="grid">${shown.join("")}</div>` : "";
  }

  // ---- Topics -------------------------------------------------------------

  _now(t, deviceId) {
    const src = sources(this._hass, deviceId);
    if (!src) return `<div class="empty">…</div>`;
    const activity = this._stateOf(src.activity);
    const since = activity?.last_changed ? t.since(this._when(activity.last_changed)) : "";
    const running = this._running(src);
    return this._grid([
      this._tile(src.activity, t.tiles.activity, since, undefined, running, t.hints.activity),
      this._tile(src.compressor, t.tiles.compressor, "", undefined, running, t.hints.compressor),
      this._tile(this._config.heat_power, t.tiles.heat_power, "", undefined, false, t.hints.heat_power),
      this._tile(this._config.electric_power, t.tiles.electric_power, "", undefined, false, t.hints.electric_power),
      this._tile(src.outdoor_temp, t.tiles.outdoor_temp, "", undefined, false, t.hints.outdoor_temp),
      this._tile(src.flow_temp, t.tiles.flow_temp, "", undefined, false, t.hints.flow_temp),
      this._tile(src.return_temp, t.tiles.return_temp, "", undefined, false, t.hints.return_temp),
      this._tile(src.dhw_temp, t.tiles.dhw_temp, "", undefined, false, t.hints.dhw_temp),
    ]);
  }

  _ratios(t) {
    // "Today" is disabled by default (it swings a lot): its column only
    // shows once one of its sensors is enabled.
    const periods = RATIO_PERIODS.filter(
      (p) => p !== "today" || RATIO_SCOPES.some((scope) => this._state(`ratio_${scope}_${p}`)),
    );
    // Many heat pumps report cooling counters with cooling switched off: the
    // cooling row only shows once one of its figures has a value.
    const shown = (scope) => periods.some((p) => {
      const state = this._state(`ratio_${scope}_${p}`);
      return state && (scope !== "cooling" || !["unknown", "unavailable"].includes(state.state));
    });
    const rows = RATIO_SCOPES.filter(shown)
      .map((scope) => {
        const cells = periods.map((p) => {
          const id = this._entities[`ratio_${scope}_${p}`];
          const state = this._stateOf(id);
          if (!state) return "<td>–</td>";
          return `<td class="link" data-entity="${escapeHtml(id)}">${escapeHtml(this._format(state))}</td>`;
        }).join("");
        const label = scope === "combined" ? `<b>${escapeHtml(t.scopes[scope])}</b>` : escapeHtml(t.scopes[scope]);
        return `<tr><td title="${escapeHtml(this._hint(`scope_${scope}`))}">${label}</td>${cells}</tr>`;
      });
    if (!rows.length) return "";
    const head = `<tr><th></th>${periods.map((p) => `<th title="${escapeHtml(this._hint(`period_${p}`))}">${escapeHtml(t.periods[p])}</th>`).join("")}</tr>`;
    return `<div class="wrap"><table>${head}${rows.join("")}</table></div>`;
  }

  _health(t) {
    // A hybrid's boiler often defrosts: a heater counter that never moved
    // since setup means no heater, and its checks would only say "fine".
    const hybrid = Boolean(this._entities.heat_pump_share_season || this._entities.heat_pump_share_month);
    const rows = CHECKS.map((check) => {
      const problemId = this._entities[check];
      const statusId = this._entities[`${check}_status`];
      const binary = this._stateOf(problemId);
      const status = this._stateOf(statusId);
      if (!binary && !status) return "";
      if (hybrid && AUX_CHECKS.has(check) && binary?.attributes.aux_used === false) return "";
      const attrs = binary?.attributes || {};
      const reason = attrs.reason;
      let cls = "";
      let text;
      if (status && !["unknown", "unavailable"].includes(status.state)) {
        cls = status.state === "ok" ? "ok" : status.state === "problem" ? "problem" : "";
        text = this._format(status);
      } else if (binary && !reason && ["on", "off"].includes(binary.state)) {
        cls = binary.state === "on" ? "problem" : "ok";
        text = binary.state === "on" ? t.problem : t.fine;
      } else {
        text = (reason && (t.reasons[reason] || reason)) || t.unknown;
      }
      let detail = "";
      if (cls && binary && !reason) {
        try {
          detail = t.detail[check](attrs, (v, d) => this._num(v, d));
        } catch (e) {
          detail = "";
        }
      }
      return `<div class="row" data-entity="${escapeHtml(problemId || statusId)}"><div class="dot ${cls}"></div><div>`
        + `<div class="name">${escapeHtml(t.checks[check])}</div>`
        + `<div class="text">${escapeHtml(text)}${detail ? ` · ${escapeHtml(detail)}` : ""}</div></div></div>`;
    }).filter(Boolean);
    return rows.join("");
  }

  _cycling(t) {
    const d = this._state("defrosts_today")?.attributes || {};
    const season = this._state("starts_season")?.attributes || {};
    return this._grid([
      this._own("starts_today", t.tiles.starts_today),
      this._own("runtime_today", t.tiles.runtime_today),
      this._own("run_minutes_today", t.tiles.run_minutes_today, this._runWeek(t)),
      this._own("shortest_pause_today", t.tiles.shortest_pause_today),
      this._own("short_runs_today", t.tiles.short_runs_today),
      this._own("defrosts_today", t.tiles.defrosts_today,
        d.defrosts_7d !== undefined ? t.times(d.defrosts_7d, this._num(d.mean_minutes_7d, 1)) : ""),
      this._spread(t),
      this._startsPerYear(t),
      this._own("starts_season", t.tiles.starts_season,
        season.per_day !== undefined ? t.perDay(this._num(season.per_day, 1)) : ""),
      this._own("standby_power_7d", t.tiles.standby_power_7d),
      this._duty(t, "continuous_below"),
      this._duty(t, "short_runs_from"),
    ]) + this._dutyChart(t);
  }

  /** "7 days: mean 248 min" under today's run time per start. */
  _runWeek(t) {
    const state = this._state("run_minutes_week");
    if (!state || Number.isNaN(Number(state.state)) || state.state === "") return "";
    return t.runWeek(this._num(state.state, 0));
  }

  /** Spread 7 days: what it is a mean of (cold days, heating only), or the
   * mean of all days while there are too few cold ones. */
  _spread(t) {
    const state = this._state("spread_7d");
    if (!state) return "";
    const a = state.attributes;
    const known = !Number.isNaN(Number(state.state)) && state.state !== "";
    let extra = "";
    if (known && a.cold_below !== undefined) extra = t.spreadCold(this._num(a.cold_below, 0));
    else if (!known && a.all_days !== null && a.all_days !== undefined) extra = t.spreadAll(this._num(a.all_days, 1));
    return this._own("spread_7d", t.tiles.spread_7d, extra);
  }

  /** "Runs continuously below" / "Short runs from" (duty.py): the previous
   * season when it is the one shown, the expectation from heat load and
   * smallest power, or why there is no value. */
  _duty(t, key) {
    const state = this._state(key);
    if (!state) return "";
    const a = state.attributes;
    const parts = [];
    if (state.state === "unknown" || state.state === "unavailable") {
      if (a.reason && t.dutyReasons[a.reason]) parts.push(t.dutyReasons[a.reason]);
    } else if (a.season === "previous") {
      parts.push(t.previousSeason);
    }
    if (key === "continuous_below" && a.expected_continuous_below !== null && a.expected_continuous_below !== undefined) {
      parts.push(t.dutyExpected(this._num(a.expected_continuous_below, 0)));
    } else if (key === "continuous_below" && a.expected_continuous_below_measured !== null && a.expected_continuous_below_measured !== undefined) {
      // Without the data sheet's smallest power: from the measured one (power.py).
      parts.push(t.dutyExpectedMeasured(this._num(a.expected_continuous_below_measured, 0)));
    }
    return this._own(key, t.tiles[key], parts.join(" · "));
  }

  /** Share of the time the compressor heats per 2-K outdoor class, of the
   * season the sensors show; the minutes per start in the tooltip. */
  _dutyChart(t) {
    const state = this._state("continuous_below");
    const counted = (state?.attributes.classes || []).filter((c) => c.hours >= (state.attributes.min_class_hours ?? 24));
    // Summer classes without any heating would only stretch the axis: up to
    // one class above the warmest with heating.
    const last = counted.map((c) => c.share_percent > 0).lastIndexOf(true);
    const rows = counted.slice(0, last + 2);
    if (rows.length < 2) return "";
    const series = [{
      color: COLORS.current,
      label: t.dutySeries,
      line: true,
      points: rows.map((c) => [c.lower + 1, c.share_percent]),
    }];
    const shownName = this._shownSeasonName(t, state.attributes.season);
    // The other season beside it (duty.py "other_classes"): in autumn the
    // current one, as far as it has enough hours, up to the warmest class the
    // shown season reaches.
    const top = rows[rows.length - 1].lower;
    const others = (state.attributes.other_classes || []).filter((c) => c.lower <= top);
    const otherName = this._otherSeasonName(t, state.attributes.season);
    const both = others.length >= 2 && otherName;
    if (both) {
      if (shownName) series[0].label = `${t.dutySeries} · ${shownName}`;
      series.push({
        color: COLORS.heatDhw,
        label: `${t.dutySeries} · ${otherName}`,
        line: true,
        points: others.map((c) => [c.lower + 1, c.share_percent]),
      });
    }
    const title = (name) => (both ? name : this._seasonTitle(t, name, state.attributes.season));
    return `<div class="charts">${this._xyChart(title(t.dutyChart), "%", series, this._entities.continuous_below, 0, 0)}`
      + `${this._powerChart(t, state.attributes, rows, others, otherName)}</div>`;
  }

  /** Demand and smallest heat per full heating hour per outdoor class
   * (power.py), the largest measured power as a dot in the coldest class:
   * where the demand falls below the smallest power, the unit has to cycle. */
  _powerChart(t, a, rows, others = [], otherName = "") {
    const has = (v) => v !== null && v !== undefined;
    const line = (key, color, label, from = rows) => ({
      color,
      label,
      line: true,
      points: from.filter((c) => has(c[key])).map((c) => [c.lower + 1, c[key]]),
    });
    // The other season's smallest power: does the unit cycle as before?
    const other = otherName ? line("min_kw", COLORS.heatDhw, `${t.powerMin} · ${otherName}`, others) : null;
    const both = other !== null && other.points.length >= 2;
    const shownName = both ? this._shownSeasonName(t, a.season) : "";
    const suffix = shownName ? ` · ${shownName}` : "";
    const series = [
      line("demand_kw", COLORS.previous, `${t.powerDemand}${suffix}`),
      line("min_kw", COLORS.current, `${t.powerMin}${suffix}`),
      ...(both ? [other] : []),
    ].filter((s) => s.points.length >= 2);
    if (!series.length) return "";
    if (has(a.measured_max_kw) && has(a.measured_max_class)) {
      // A ring in its own colour with its value: not to be mistaken for the
      // smallest power.
      series.push({
        color: COLORS.lower_possible,
        label: t.powerMax,
        ring: true,
        tag: true,
        points: [[a.measured_max_class + 1, a.measured_max_kw]],
      });
    }
    const title = both ? t.powerChart : this._seasonTitle(t, t.powerChart, a.season);
    return this._xyChart(title, "kW", series, this._entities.continuous_below, 0, 1);
  }

  /** Name of the season the charts show (attribute "season"). */
  _shownSeasonName(t, season) {
    return { current: t.current, previous: t.previousSeason }[season] || "";
  }

  /** Name of the season the charts show beside the chosen one. */
  _otherSeasonName(t, season) {
    return { previous: t.current, current: t.previousSeason }[season] || "";
  }

  /** Chart title with the season its classes come from (duty.py "season"):
   * the previous one in autumn, before the current one has enough hours. */
  _seasonTitle(t, name, season) {
    const label = { current: t.current, previous: t.previousSeason }[season];
    return label ? `${name} · ${label}` : name;
  }

  /** Starts per year ("starts_per_year", cycling.py): counted over the last
   * 12 months, else projected with the heating days or from the last 7 days;
   * with its place in the Fraunhofer field test. */
  _startsPerYear(t) {
    const id = this._entities.starts_per_year;
    const state = this._state("starts_per_year");
    if (!state) return "";
    const a = state.attributes;
    const cls = t.fieldClasses[a.field_class] || "";
    const perYear = Number(state.state);
    if (!a.method || !Number.isFinite(perYear)) {
      const why = a.starts_7d_reason === "too_few_days"
        ? t.projectionDays(a.starts_7d_days ?? 0, PROJECTION_DAYS)
        : (t.reasons[a.starts_7d_reason] || t.unknown);
      return this._tile(id, t.tiles.starts_per_year, why, "–", false, t.hints.starts_per_year);
    }
    if (a.method === "last_12_months") {
      return this._tile(id, t.tiles.starts_per_year, t.lastTwelveMonths(cls), this._num(perYear, 0), false, t.hints.starts_per_year);
    }
    if (a.method === "heating_days") {
      return this._tile(id, t.tiles.starts_per_year,
        t.projectedHeatingDays(this._num(a.heating_days_per_year, 0), cls), `≈ ${this._num(perYear, 0)}`);
    }
    // Projected from the hours with a known compressor state: "7" when the
    // week was complete (23 or 25 hours on a DST day), else "6,6".
    const hours = a.starts_7d_observed_hours;
    const full = PROJECTION_DAYS * 24;
    const days = hours === null || hours === undefined || Math.abs(hours - full) <= 1
      ? this._num(PROJECTION_DAYS, 0) : this._num(hours / 24, 1);
    return this._tile(id, t.tiles.starts_per_year, t.projected(days, cls), `≈ ${this._num(perYear, 0)}`, false, t.hints.starts_per_year);
  }

  _dhw(t) {
    const last = this._state("ratio_dhw_last_charge")?.attributes || {};
    const charges = this._state("ratio_dhw_charges_30d")?.attributes || {};
    return this._grid([
      this._own("ratio_dhw_last_charge", t.tiles.ratio_dhw_last_charge, last.minutes !== undefined
        ? `${last.minutes} min · ${this._num(last.start_temp, 1)} → ${this._num(last.max_temp, 1)} °C` : ""),
      this._own("ratio_dhw_charges_30d", t.tiles.ratio_dhw_charges_30d, charges.charges !== undefined
        ? t.charges(charges.charges, this._num(charges.mean_minutes, 0)) : ""),
      this._dhwColder(t),
    ]);
  }

  /** What hot water 2 K colder would save a year ("dhw_colder_saving",
   * carnot.colder_dhw): from the charges of 30 days; euro with the fixed
   * electricity price. Hidden until there are enough charges. */
  _dhwColder(t) {
    const state = this._state("dhw_colder_saving");
    const kwh = Number(state?.state);
    if (!state || state.state === "" || !Number.isFinite(kwh)) return "";
    const a = state.attributes;
    const parts = [];
    if (a.eur_per_year !== null && a.eur_per_year !== undefined) parts.push(t.lowerFlowEuro(this._num(a.eur_per_year, 0)));
    parts.push(t.perYearFrom(this._num(a.days, 0)));
    return this._tile(this._entities.dhw_colder_saving, t.dhwColder, parts.join(" · "), t.lowerFlowValue(this._num(kwh, 0)), false, t.hints.dhw_colder_saving);
  }

  _costs(t) {
    // "today" and "yesterday" are off by default: without a state no tile.
    return this._grid(["cost_today", "cost_yesterday", "cost_month", "cost_season", "heat_cost_season", "gas_savings_season"]
      .map((key) => (key === "heat_cost_season" ? this._heatCost(t)
        : this._own(key, t.tiles[key], key.startsWith("cost_") ? this._ownShare(t, key) : ""))));
  }

  /** "5,5 ct/kWh" instead of "0,055 EUR/kWh". */
  _heatCost(t) {
    const id = this._entities.heat_cost_season;
    const state = this._stateOf(id);
    if (!state) return "";
    const unit = state.attributes.unit_of_measurement || "";
    const euro = /^(EUR|€)\s*\/\s*kWh$/.test(unit.trim());
    const value = euro && state.state !== "" && !Number.isNaN(Number(state.state))
      ? t.centsPerKwh(this._num(Number(state.state) * 100, 1)) : undefined;
    return this._tile(id, t.tiles.heat_cost_season, "", value, false, t.hints.heat_cost_season);
  }

  /** "own 102 kWh · grid 287 kWh · own share heating 31 %, DHW 58 %": own electricity
   * (PV, battery) and grid electricity of the period, with the own share per
   * mode; only with the grid import meter (allocation.py). Without the kWh
   * (older versions) the shares alone, "own share heating 31 %". */
  _ownShare(t, key) {
    const a = this._state(key)?.attributes || {};
    const shares = a.own_share_by_mode || {};
    const parts = Object.keys(t.ownModes)
      .filter((mode) => shares[mode] !== undefined && shares[mode] !== null)
      .map((mode) => `${t.ownModes[mode]} ${this._num(shares[mode] * 100, 0)} %`);
    if (typeof a.kwh_own === "number" && typeof a.kwh_from_grid === "number") {
      const kwh = (v) => this._num(v, v < 10 ? 1 : 0);
      return t.ownKwh(kwh(a.kwh_own), kwh(a.kwh_from_grid), parts.join(", "));
    }
    return parts.length ? t.ownShare(parts.join(", ")) : "";
  }

  _hybrid(t) {
    const share = (key) => {
      const a = this._state(key)?.attributes || {};
      return this._own(key, t.tiles[key], a.with_dhw !== undefined && a.with_dhw !== null ? t.withDhw(this._num(a.with_dhw, 0)) : "");
    };
    return this._grid([
      share("heat_pump_share_month"),
      share("heat_pump_share_season"),
      this._own("boiler_heat_heating", t.tiles.boiler_heat_heating),
      this._own("boiler_heat_dhw", t.tiles.boiler_heat_dhw),
    ]);
  }

  _analysis(t) {
    const charts = [];
    const curve = this._state("performance_curve_heating");
    if (curve) {
      const series = [
        ["previous", t.previousSeason, curve.attributes.previous],
        ["current", t.current, curve.attributes.current],
      ].map(([key, label, rows]) => ({
        color: COLORS[key],
        label,
        line: true,
        points: (rows || []).filter((r) => r.ratio !== null && r.ratio !== undefined)
          .map((r) => [(r.lower + r.upper) / 2, r.ratio]),
      })).filter((s) => s.points.length);
      if (series.length) {
        charts.push(this._xyChart(t.curve, "", series, this._entities.performance_curve_heating, undefined, 2));
      }
    }
    const signature = this._signature(t, "heat_load_per_kelvin");
    if (signature) charts.push(signature);
    const heatingCurve = this._heatingCurve(t);
    if (heatingCurve) charts.push(heatingCurve);
    const flow = this._state("flow_at_zero")?.attributes || {};
    const perDegree = this._state("heat_per_degree_day_season")?.attributes || {};
    const previous = (v, digits, unit = "") => (v !== undefined && v !== null ? `${t.previous} ${this._num(v, digits)}${unit}` : "");
    // The heat load comes from the last complete season or, without a
    // usable one, from the current season so far (attribute season); the
    // first tile says so once there is a value, before that the progress.
    const load = this._state("heat_load_per_kelvin")?.attributes || {};
    const fromCurrent = load.season === "current" && load.sufficient ? t.current : "";
    const tiles = this._grid([
      this._own("heat_load_per_kelvin", t.tiles.heat_load_per_kelvin, this._signatureProgress(t, "heat_load_per_kelvin") || fromCurrent),
      this._own("heat_load_design", t.tiles.heat_load_design),
      this._own("heating_limit", t.tiles.heating_limit, this._preliminaryLimit(t, "heat_load_per_kelvin", "heating_limit")),
      this._own("heat_per_degree_day_season", t.tiles.heat_per_degree_day_season, this._sameLastYear(t, perDegree)
        || previous(perDegree.previous_season, 2)),
      this._own("flow_at_zero", t.tiles.flow_at_zero, previous(flow.previous_season, 1, " °C")),
      this._own("oversize_factor", t.tiles.oversize_factor),
      this._efficiencyFactor(t),
      this._lowerFlow(t),
    ]);
    return (charts.length ? `<div class="charts">${charts.join("")}</div>` : "") + tiles;
  }

  /** Carnot efficiency factor while heating (carnot.py): the field range of
   * Fraunhofer ISE beside it; without a return temperature a note instead
   * (the factor comes out too high); before 14 heating days the progress.
   * With the brine as the source (source_signal "source_temp") "source:
   * brine" in front; field_reference then holds the brine/water values. */
  _efficiencyFactor(t) {
    const state = this._state("efficiency_factor");
    if (!state) return "";
    const a = state.attributes;
    const brine = a.source_signal === "source_temp";
    let extra = "";
    if (a.reason === "too_few_days") {
      extra = t.factorDays(a.days ?? 0, 14);
    } else if (a.sink === "flow_only") {
      extra = brine ? `${t.factorBrine} · ${t.factorFlowOnly}` : t.factorFlowOnly;
    } else if (a.field_reference) {
      // The field test covers November to March: the winter compares with it.
      const field = t.factorField(this._num(a.field_reference.min, 2), this._num(a.field_reference.max, 2));
      const winter = a.winter?.value;
      extra = winter !== null && winter !== undefined
        ? `${t.factorWinter} ${this._num(winter, 2)} · ${field}` : field;
      if (brine) extra = `${t.factorBrine} · ${extra}`;
    } else if (brine) {
      extra = t.factorBrine;
    }
    return this._own("efficiency_factor", t.tiles.efficiency_factor, extra);
  }

  /** What a heating curve 2 K lower would have saved ("lower_flow_saving",
   * carnot.py): the previous season when it has a value (a whole season),
   * else the current one so far; euro with the fixed electricity price. */
  _lowerFlow(t) {
    const state = this._state("lower_flow_saving");
    const kwh = Number(state?.state);
    if (!state || state.state === "" || !Number.isFinite(kwh)) return "";
    const a = state.attributes;
    const parts = [];
    if (a.eur !== null && a.eur !== undefined) parts.push(t.lowerFlowEuro(this._num(a.eur, 0)));
    parts.push(a.period === "previous_season" ? t.previousSeason : t.seasonSoFar);
    return this._tile(this._entities.lower_flow_saving, t.lowerFlow, parts.join(" · "), t.lowerFlowValue(this._num(kwh, 0)), false, t.hints.lower_flow_saving);
  }

  /** The measured heating curve (attributes of "flow at 0 °C",
   * heating_curve.py): flow of each heating day over its outdoor mean and
   * the line through them. With the heating curve check (rooms.py), the
   * days take the colour of their band's verdict; the legend says that the
   * grey ones have none yet. Outliers left out of the line (outlier_points)
   * are drawn pale. */
  _heatingCurve(t) {
    const state = this._state("flow_at_zero");
    if (!state) return "";
    const a = state.attributes;
    const points = (a.points || []).filter((p) => Array.isArray(p) && p.length === 2)
      .sort((p, q) => p[0] - q[0]);
    if (points.length < 2) return "";
    // Only there with rooms named in the settings (binary_sensor.py).
    const check = this._state("heating_curve_high");
    const checked = Boolean(check) && check.state !== "unavailable";
    const verdicts = {};
    for (const b of check?.attributes?.bands || []) {
      if (CURVE_BANDS[b.band] && t.curveBands[b.verdict]) verdicts[b.band] = b.verdict;
    }
    const bandOf = (x) => Object.keys(CURVE_BANDS)
      .find((k) => x >= CURVE_BANDS[k][0] && x < CURVE_BANDS[k][1]);
    const groups = {};
    for (const p of points) {
      const key = verdicts[bandOf(p[0])] || "days";
      (groups[key] ||= []).push(p);
    }
    const series = Object.entries(groups).map(([key, pts]) => ({
      color: key === "days" ? COLORS.standby : COLORS[key],
      label: key !== "days" ? t.curveBands[key] : checked ? t.curveNoVerdict : t.curveDays,
      line: false,
      points: pts,
    }));
    const outliers = (a.outlier_points || []).filter((p) => Array.isArray(p) && p.length === 2);
    if (outliers.length) {
      series.unshift({ color: COLORS.outlier, label: t.curveOutliers, line: false, points: outliers });
    }
    const at0 = state.state === "" ? NaN : Number(state.state);
    if (Number.isFinite(at0) && a.slope !== null && a.slope !== undefined) {
      const lo = points[0][0];
      const hi = points[points.length - 1][0];
      // A weak fit (R² below 0.3): the line hardly says anything, e.g. a
      // flat curve whose mild days run above it at the smallest power.
      const weak = a.r_squared !== null && a.r_squared !== undefined && a.r_squared < CURVE_R2_SURE;
      series.push({
        color: COLORS.current,
        label: weak ? t.lineUncertain(this._num(a.r_squared, 2)) : t.line,
        line: true,
        points: [[lo, at0 + a.slope * lo], [hi, at0 + a.slope * hi]],
      });
    }
    return this._xyChart(t.heatingCurve, "°C", series, this._entities.flow_at_zero, undefined, 1);
  }

  /** Energy signature of a heat load sensor (attributes of heat_load.py):
   * the weeks and the line, also a preliminary one. */
  _signature(t, key) {
    const load = this._state(key);
    if (!load) return "";
    const a = load.attributes;
    const weeks = (a.weeks || []).map((w) => [w.mean_outdoor, w.power_kw]).sort((x, y) => x[0] - y[0]);
    const series = [];
    // A heat pump's signature names its season (gas: the last 365 days).
    const season = { current: t.current, previous: t.previousSeason }[a.season];
    const label = season ? `${t.weeks} (${season})` : t.weeks;
    if (weeks.length) series.push({ color: COLORS.previous, label, line: false, points: weeks });
    if (a.intercept_kw !== null && a.intercept_kw !== undefined && a.slope_kw_per_k !== null && a.slope_kw_per_k !== undefined) {
      const lo = a.design_temp ?? Math.min(-12, ...weeks.map((w) => w[0]));
      const hi = a.heating_limit ?? 15;
      series.push({
        color: COLORS.current,
        label: a.sufficient === false ? t.preliminaryLine : t.line,
        line: true,
        points: [[lo, a.intercept_kw + a.slope_kw_per_k * lo], [hi, Math.max(0, a.intercept_kw + a.slope_kw_per_k * hi)]],
      });
    }
    return series.length ? this._xyChart(t.signature, "kW", series, this._entities[key], 0, 2) : "";
  }

  /** What the signature still lacks while the heat load is unknown, e.g.
   * "2 of 8 weeks · 0 of 5 frost days"; empty with a value. */
  _signatureProgress(t, key) {
    const state = this._state(key);
    const load = state?.attributes || {};
    if (state?.state !== "unknown" || load.week_count === undefined) return "";
    const n = (v, d) => this._num(v, d);
    return [
      ["weeks", load.week_count, SIGNATURE_NEEDS.weeks, 0],
      ["spread", load.spread ?? 0, SIGNATURE_NEEDS.spread, 1],
      ["frost_days", load.frost_days ?? 0, SIGNATURE_NEEDS.frost_days, 0],
    ].filter(([, have, need]) => have < need).map(([k, have, need, digits]) => t.progress[k](n(have, digits), need)).join(" · ");
  }

  /** "preliminary 13.8 °C" while the heating limit is unknown but the
   * signature has a preliminary line. */
  _preliminaryLimit(t, loadKey, limitKey) {
    const load = this._state(loadKey)?.attributes || {};
    const limit = this._state(limitKey);
    return limit?.state === "unknown" && load.preliminary && load.heating_limit !== null && load.heating_limit !== undefined
      ? t.preliminaryValue(`${this._num(load.heating_limit, 1)} °C`) : "";
  }

  /** A tile of the boiler: an unknown value says why. */
  _boilerTile(t, key, extra = "") {
    const state = this._state(key);
    if (!state) return "";
    const reason = state.attributes.reason;
    const unknown = ["unknown", "unavailable"].includes(state.state);
    const why = unknown && reason ? t.reasons[reason] || reason : "";
    return this._own(key, t.tiles[key], extra || why);
  }

  _boiler(t) {
    const n = (v, d) => this._num(v, d);
    // Heat load still unknown: what the data still lack (weeks, spread, frost).
    const progress = this._signatureProgress(t, "gas_heat_load_per_kelvin");
    const preliminaryLimit = this._preliminaryLimit(t, "gas_heat_load_per_kelvin", "gas_heating_limit");
    const fuel = this._entities.oil_consumption_year ? "oil" : "gas";
    const used = this._state(`${fuel}_consumption_year`)?.attributes || {};
    const usedExtra = [
      used.litres !== undefined && used.litres !== null ? t.litres(n(used.litres, 0)) : "",
      used.complete === false && used.days !== undefined ? t.days(used.days) : "",
    ].filter(Boolean).join(" · ");
    const signature = this._signature(t, "gas_heat_load_per_kelvin");
    const tiles = this._grid([
      this._boilerTile(t, "gas_heat_load_per_kelvin", progress),
      this._boilerTile(t, "gas_heat_load_design"),
      this._boilerTile(t, "gas_heating_limit", preliminaryLimit),
      this._boilerTile(t, "gas_heat_per_degree_day"),
      this._boilerTile(t, "gas_flow_at_zero"),
      this._boilerTile(t, "gas_flow_at_design"),
      this._boilerTile(t, "gas_dhw_share"),
      this._boilerTile(t, `${fuel}_consumption_year`, usedExtra),
      this._boilerTile(t, `${fuel}_cost_year`),
    ]);
    const burner = this._grid(BURNER_KEYS.map((key) => this._boilerTile(t, key)));
    return (signature ? `<div class="charts">${signature}</div>` : "") + tiles
      + (burner ? `<div class="block"><div class="caption">${escapeHtml(t.burnerRecent)}</div>${burner}</div>` : "")
      + this._burnerBands(t);
  }

  /** Starts and run time per band of the daily outdoor mean (attribute
   * by_outdoor of the burner sensors): on mild days a boiler cycles. */
  _burnerBands(t) {
    const key = BURNER_KEYS.find((k) => Array.isArray(this._state(k)?.attributes.by_outdoor));
    const bands = key ? this._state(key).attributes.by_outdoor : [];
    if (!bands.length) return "";
    const n = (v, d) => this._num(v, d);
    const label = (b) => (b.from === null ? t.bandBelow(n(b.to, 0))
      : b.to === null ? t.bandFrom(n(b.from, 0)) : t.band(n(b.from, 0), n(b.to, 0)));
    // Only the columns the counters give (starts and/or run time).
    const cols = BURNER_COLUMNS.filter(([field]) => bands.some((b) => b[field] !== null && b[field] !== undefined));
    const head = `<tr><th>${escapeHtml(t.burnerHead.outdoor)}</th><th>${escapeHtml(t.burnerHead.days)}</th>`
      + cols.map(([field]) => `<th>${escapeHtml(t.burnerHead[field])}</th>`).join("") + "</tr>";
    const rows = bands.map((b) => `<tr><td>${escapeHtml(label(b))}</td><td>${n(b.days, 0)}</td>`
      + cols.map(([field, digits]) => `<td>${n(b[field], digits)}</td>`).join("") + "</tr>").join("");
    return `<div class="block"><div class="caption">${escapeHtml(t.burnerBands)}</div>`
      + `<div class="wrap"><table>${head}${rows}</table></div></div>`;
  }

  _months(t, deviceId) {
    const ids = MONTH_KEYS.map((k) => this._entities[k]).filter(Boolean);
    if (!ids.length) return "";
    // The outdoor temperature of the source (mean, min, max per month), in
    // the same request; read again once the sources are known.
    const outdoor = sources(this._hass, deviceId)?.outdoor_temp;
    const cache = this._monthCache;
    const stale = !cache || cache.deviceId !== deviceId || cache.outdoor !== outdoor
      || Date.now() - cache.at > 3600 * 1000;
    if (stale && !this._monthLoading) {
      this._monthLoading = true;
      // 13 months back; the recorder cuts months in the server's time zone,
      // the last twelve are shown.
      const start = new Date(Date.now() - 400 * 86400000);
      this._hass.callWS({
        type: "recorder/statistics_during_period",
        start_time: start.toISOString(),
        statistic_ids: outdoor ? [...ids, outdoor] : ids,
        period: "month",
        types: ["change", "mean", "min", "max"],
        units: { energy: "kWh", temperature: "°C" },
      }).then((rows) => {
        this._monthCache = { deviceId, outdoor, at: Date.now(), rows };
      }).catch(() => {
        this._monthCache = { deviceId, outdoor, at: Date.now(), rows: {} };
      }).finally(() => {
        this._monthLoading = false;
        this._states = null;
        this._render();
      });
    }
    if (!this._monthCache) return `<div class="empty">…</div>`;
    const rows = this._monthCache.rows || {};
    const months = new Map();
    for (const key of MONTH_KEYS) {
      for (const row of rows[this._entities[key]] || []) {
        const m = months.get(row.start) || {};
        m[key] = (m[key] || 0) + (row.change || 0);
        months.set(row.start, m);
      }
    }
    if (!months.size) return `<div class="empty">${escapeHtml(t.noStatistics)}</div>`;
    // Exactly twelve months, as the recorder cuts them (in the server's time
    // zone): the newest with statistics - this month, the own sensors write
    // every hour - and the eleven before, gaps included.
    const byKey = new Map([...months.entries()].map(([start, m]) => [this._monthKey(start), m]));
    const keys = this._monthsUpTo([...byKey.keys()].sort().at(-1), 12);
    // Without long-term statistics (no state class) the sensor has no mean.
    const temps = new Map();
    for (const row of (this._monthCache.outdoor && rows[this._monthCache.outdoor]) || []) {
      if (row.mean === null || row.mean === undefined) continue;
      temps.set(this._monthKey(row.start), { mean: row.mean, min: row.min ?? row.mean, max: row.max ?? row.mean });
    }
    return this._monthChart(t, keys.map((k) => [k, byKey.get(k) || {}]), this._seasonKey(), temps);
  }

  /** "2026-07" of a time, in the server's time zone. */
  _monthKey(time) {
    const parts = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", timeZone: this._hass.config?.time_zone })
      .formatToParts(new Date(time));
    const get = (type) => parts.find((p) => p.type === type).value;
    return `${get("year")}-${get("month")}`;
  }

  /** Keys of `count` months up to `last` ("2026-11"), oldest first. */
  _monthsUpTo(last, count) {
    const [year, month] = last.split("-").map(Number);
    const keys = [];
    for (let i = count - 1; i >= 0; i--) {
      const total = year * 12 + (month - 1) - i;
      keys.push(`${Math.floor(total / 12)}-${String((total % 12) + 1).padStart(2, "0")}`);
    }
    return keys;
  }

  /** Month key of the current season's start (attribute period_start). */
  _seasonKey() {
    for (const key of SEASON_KEYS) {
      const start = this._state(key)?.attributes?.period_start;
      if (start) return this._monthKey(start);
    }
    return undefined;
  }

  // ---- Charts -------------------------------------------------------------

  /** Points and lines over the outdoor temperature (°C on x). */
  _xyChart(caption, unit, series, entityId, yMin, digits) {
    const W = 320;
    const H = 160;
    const L = 30;
    const B = 22;
    const all = series.flatMap((s) => s.points);
    const x0 = Math.floor(Math.min(...all.map((p) => p[0])) / 5) * 5;
    let x1 = Math.ceil(Math.max(...all.map((p) => p[0])) / 5) * 5;
    if (x1 - x0 < 10) x1 = x0 + 10;
    const low = yMin ?? Math.min(...all.map((p) => p[1]));
    const high = Math.max(...all.map((p) => p[1]));
    const step = niceStep(Math.max(high - low, 0.1) / 4);
    const y0 = Math.floor(low / step) * step;
    let y1 = Math.ceil(high / step) * step;
    if (y1 <= y0) y1 = y0 + step;
    const x = (v) => L + ((v - x0) / (x1 - x0)) * (W - L - 6);
    const y = (v) => 6 + (1 - (v - y0) / (y1 - y0)) * (H - B - 6);
    let grid = "";
    for (let v = y0; v <= y1 + step / 2; v += step) {
      grid += `<line class="axis" x1="${L}" x2="${W - 6}" y1="${y(v)}" y2="${y(v)}" stroke-dasharray="2 3"/>`
        + `<text x="${L - 4}" y="${y(v) + 3}" text-anchor="end">${this._num(v, stepDigits(step))}</text>`;
    }
    // The last label ends at the right edge instead of being cut off there.
    for (let v = x0; v <= x1; v += 5) {
      grid += `<text x="${x(v)}" y="${H - 6}" text-anchor="${v + 5 > x1 ? "end" : "middle"}">${v} °C</text>`;
    }
    const marks = series.map((s) => {
      const pts = s.points.map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`);
      const line = s.line && pts.length > 1 ? `<polyline points="${pts.join(" ")}" fill="none" stroke="${s.color}" stroke-width="2"/>` : "";
      const shape = s.ring ? 'r="4.5" fill="none" stroke-width="2" stroke' : `r="${s.line ? 2.5 : 3.5}" fill`;
      const dots = s.points.map((p) => `<circle cx="${x(p[0]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" ${shape}="${s.color}">`
        + `<title>${escapeHtml(s.label)}: ${this._num(p[0], 1)} °C · ${this._num(p[1], digits)}${unit ? ` ${unit}` : ""}</title></circle>`
        + (s.tag ? `<text class="tag" x="${(x(p[0]) + 8).toFixed(1)}" y="${(y(p[1]) + 3).toFixed(1)}" style="fill:${s.color}">`
          + `${this._num(p[1], digits)}${unit ? ` ${unit}` : ""}</text>` : "")).join("");
      return line + dots;
    }).join("");
    const legend = series.map((s) => `<span${s.ring ? ' class="ring"' : ""} style="--c:${s.color}">${escapeHtml(s.label)}</span>`).join("");
    return `<div class="chart" data-entity="${escapeHtml(entityId)}"><div class="caption">${escapeHtml(caption)}${unit ? ` (${escapeHtml(unit)})` : ""}</div>`
      + `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${escapeHtml(caption)}">${grid}${marks}</svg>`
      + `<div class="legend">${legend}</div></div>`;
  }

  /** Two stacked bars per month: heat (heating, hot water) and electricity
   * (heating, hot water, standby), the performance factor above. Months of
   * the current season (as the figures above) in full colour, those before
   * paler, a thin line where the season begins. With `temps` (month key ->
   * mean, min, max in °C) the outdoor temperature on a second axis: the
   * mean as a line, min to max as a pale band behind the bars. */
  _monthChart(t, months, seasonKey, temps) {
    const W = this._chartWidth();
    this._drawnWidth = W;
    const H = 200;
    const L = 34;
    const B = 22;
    const T = 24;
    const sum = (m, keys) => keys.reduce((s, k) => s + Math.max(0, m[k] || 0), 0);
    const heatKeys = ["heat_heating", "heat_dhw"];
    const elecKeys = ["electricity_heating", "electricity_dhw", "standby"];
    const high = Math.max(1, ...months.map(([, m]) => Math.max(sum(m, heatKeys), sum(m, elecKeys))));
    const step = niceStep(high / 4);
    const y1 = Math.ceil(high / step) * step;
    const y = (v) => T + (1 - v / y1) * (H - B - T);
    const temp = months.map(([key]) => temps?.get(key));
    const hasTemp = temp.some(Boolean);
    const R = hasTemp ? 30 : 6;
    const slot = (W - L - R) / months.length;
    const bar = Math.max(3, slot * 0.34);
    const lang = this._hass.locale?.language || "en";
    let grid = "";
    for (let v = 0; v <= y1 + step / 2; v += step) {
      grid += `<line class="axis" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke-dasharray="2 3"/>`
        + `<text x="${L - 4}" y="${y(v) + 3}" text-anchor="end">${this._num(v, stepDigits(step))}</text>`;
    }
    const { band, line } = hasTemp
      ? this._monthTemps(t, months, temp, { W, H, T, B, L, R, slot, lang })
      : { band: "", line: "" };
    grid += band;
    const colors = {
      heat_heating: COLORS.heat, heat_dhw: COLORS.heatDhw,
      electricity_heating: COLORS.elec, electricity_dhw: COLORS.elecDhw, standby: COLORS.standby,
    };
    const names = {
      heat_heating: `${t.heat} ${t.scopes.heating}`, heat_dhw: `${t.heat} ${t.scopes.dhw}`,
      electricity_heating: `${t.electricity} ${t.scopes.heating}`, electricity_dhw: `${t.electricity} ${t.scopes.dhw}`,
      standby: t.standby,
    };
    let bars = "";
    const first = seasonKey ? months.findIndex(([key]) => key >= seasonKey) : 0;
    if (first > 0) {
      // "Saison 26/27"; a season from January is a calendar year.
      const [year, month] = seasonKey.split("-").map(Number);
      const name = month === 1 ? `${year}` : `${String(year % 100).padStart(2, "0")}/${String((year + 1) % 100).padStart(2, "0")}`;
      const xd = (L + first * slot).toFixed(1);
      bars += `<line class="season" x1="${xd}" x2="${xd}" y1="4" y2="${H - B}"/>`
        + `<text x="${(L + first * slot + 4).toFixed(1)}" y="12">${escapeHtml(`${t.season} ${name}`)}</text>`;
    }
    months.forEach(([key, m], i) => {
      const [year, month] = key.split("-").map(Number);
      // Mid-month at noon UTC: the same month in every time zone.
      const date = new Date(Date.UTC(year, month - 1, 15, 12));
      const label = date.toLocaleDateString(lang, { month: "short", timeZone: "UTC" });
      const before = first > 0 && i < first;
      const x0 = L + i * slot + slot / 2 - bar - 1;
      for (const [keys, left] of [[heatKeys, x0], [elecKeys, x0 + bar + 2]]) {
        let base = 0;
        for (const key of keys) {
          const v = Math.max(0, m[key] || 0);
          if (!v) continue;
          bars += `<rect x="${left.toFixed(1)}" y="${y(base + v).toFixed(1)}" width="${bar.toFixed(1)}" height="${(y(base) - y(base + v)).toFixed(1)}" fill="${colors[key]}"${before ? ' class="before"' : ""}>`
            + `<title>${escapeHtml(label)} · ${escapeHtml(names[key])}: ${this._num(v, 0)} kWh</title></rect>`;
          base += v;
        }
      }
      const heat = sum(m, heatKeys);
      const elec = sum(m, elecKeys);
      if (heat > 0 && elec > 0) {
        bars += `<text x="${(L + i * slot + slot / 2).toFixed(1)}" y="${(y(Math.max(heat, elec)) - 3).toFixed(1)}" text-anchor="middle">${this._num(heat / elec, 1)}</text>`;
      }
      bars += `<text x="${(L + i * slot + slot / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle">${escapeHtml(label)}</text>`;
    });
    const legend = Object.keys(colors).map((k) => `<span style="--c:${colors[k]}">${escapeHtml(names[k])}</span>`).join("")
      + (hasTemp ? `<span style="--c:${COLORS.outdoor}">${escapeHtml(t.outdoorMonth)}</span>` : "");
    const target = this._entities.heat_heating || this._entities.electricity_heating;
    const units = `kWh · ${t.ratio}${hasTemp ? " · °C" : ""}`;
    return `<div class="chart months" data-entity="${escapeHtml(target)}"><div class="caption">${escapeHtml(units)} (${escapeHtml(t.lastMonths)})</div>`
      + `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${escapeHtml(t.topics.months)}">${grid}${bars}${line}</svg>`
      + `<div class="legend">${legend}</div></div>`;
  }

  /** Outdoor temperature per month on its own axis (right, °C): the band
   * from min to max and the line of the means, broken where a month has
   * no statistics. */
  _monthTemps(t, months, temp, { W, H, T, B, L, R, slot, lang }) {
    const known = temp.filter(Boolean);
    const lo = Math.min(...known.map((v) => v.min));
    const hi = Math.max(...known.map((v) => v.max));
    const step = niceStep(Math.max(hi - lo, 1) / 4);
    const t0 = Math.floor(lo / step) * step;
    let t1 = Math.ceil(hi / step) * step;
    if (t1 <= t0) t1 = t0 + step;
    const ty = (v) => T + (1 - (v - t0) / (t1 - t0)) * (H - B - T);
    const cx = (i) => L + i * slot + slot / 2;
    let band = "";
    for (let v = t0; v <= t1 + step / 2; v += step) {
      band += `<text x="${W - R + 4}" y="${(ty(v) + 3).toFixed(1)}" text-anchor="start">${this._num(v, stepDigits(step))}</text>`;
    }
    // Runs of consecutive months with a temperature.
    const runs = [];
    temp.forEach((v, i) => {
      if (!v) return;
      const run = runs.at(-1);
      if (run && run.at(-1) === i - 1) run.push(i);
      else runs.push([i]);
    });
    let line = "";
    for (const run of runs) {
      if (run.length > 1) {
        const top = run.map((i) => `${cx(i).toFixed(1)},${ty(temp[i].max).toFixed(1)}`);
        const bottom = run.slice().reverse().map((i) => `${cx(i).toFixed(1)},${ty(temp[i].min).toFixed(1)}`);
        band += `<polygon class="temp-band" style="--c:${COLORS.outdoor}" points="${[...top, ...bottom].join(" ")}"/>`;
        line += `<polyline points="${run.map((i) => `${cx(i).toFixed(1)},${ty(temp[i].mean).toFixed(1)}`).join(" ")}" fill="none" stroke="${COLORS.outdoor}" stroke-width="2"/>`;
      } else {
        const x = cx(run[0]).toFixed(1);
        band += `<line x1="${x}" x2="${x}" y1="${ty(temp[run[0]].max).toFixed(1)}" y2="${ty(temp[run[0]].min).toFixed(1)}" stroke="${COLORS.outdoor}" stroke-width="4" opacity="0.3"/>`;
      }
      for (const i of run) {
        const [year, month] = months[i][0].split("-").map(Number);
        const label = new Date(Date.UTC(year, month - 1, 15, 12)).toLocaleDateString(lang, { month: "short", timeZone: "UTC" });
        const v = temp[i];
        line += `<circle cx="${cx(i).toFixed(1)}" cy="${ty(v.mean).toFixed(1)}" r="2.5" fill="${COLORS.outdoor}">`
          + `<title>${escapeHtml(label)} · ${escapeHtml(t.outdoorMonth)}: Ø ${this._num(v.mean, 1)} °C (${this._num(v.min, 1)} … ${this._num(v.max, 1)} °C)</title></circle>`;
      }
    }
    return { band, line };
  }
}

class WaermewachtCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _render() {
    if (!this._hass || !this._config) return;
    const lang = (this._hass.locale?.language || "en").slice(0, 2);
    const t = TEXT[lang] || TEXT.en;
    const type = String(this._config.type || "");
    const topic = TOPICS.find((x) => type === `custom:waermewacht-${x}-card`);
    // Only devices the card can show: heat pumps, boilers, or (the card with
    // all topics) both.
    const kinds = topic ? [topicKind(topic)] : ["pump", "boiler"];
    const deviceLabel = topic ? t.editor[topicKind(topic) === "boiler" ? "device_boiler" : "device_id"] : t.editor.device_any;
    const devices = kinds.flatMap((kind) => wwDevices(this._hass, kind)).map((id) => {
      const entry = this._hass.devices?.[id];
      return { value: id, label: entry?.name_by_user || entry?.name || id };
    });
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.addEventListener("value-changed", (event) => {
        const value = { ...event.detail.value };
        for (const key of Object.keys(value)) {
          if (value[key] === "" || value[key] === null || (Array.isArray(value[key]) && !value[key].length)) delete value[key];
        }
        this._config = { type: this._config.type, ...value };
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true }));
      });
      this.appendChild(this._form);
    }
    this._form.computeLabel = (schema) => (schema.name === "device_id" ? deviceLabel : t.editor[schema.name] || schema.name);
    const schema = [
      { name: "device_id", selector: { select: { mode: "dropdown", options: devices } } },
      { name: "title", selector: { text: {} } },
    ];
    if (!topic) {
      // Topics for the chosen device's kind (all when none is chosen).
      const chosen = this._config.device_id && deviceKind(this._hass, this._config.device_id);
      schema.push({
        name: "sections",
        selector: {
          select: {
            multiple: true,
            options: TOPICS.filter((s) => !chosen || topicKind(s) === chosen).map((s) => ({ value: s, label: t.topics[s] })),
          },
        },
      });
    }
    if (!topic || topic === "now") {
      schema.push(
        { name: "heat_power", selector: { entity: { filter: { domain: "sensor", device_class: "power" } } } },
        { name: "electric_power", selector: { entity: { filter: { domain: "sensor", device_class: "power" } } } },
      );
    }
    this._form.hass = this._hass;
    this._form.data = this._config;
    this._form.schema = schema;
  }
}

/** One topic per card type: waermewacht-<topic>-card. */
function topicCard(topic) {
  return class extends WaermewachtCard {
    _fixedTopic() {
      return topic;
    }

    static getStubConfig(hass) {
      const devices = wwDevices(hass, topicKind(topic));
      return devices.length > 1 ? { device_id: devices[0] } : {};
    }
  };
}

if (!customElements.get("waermewacht-card")) {
  customElements.define("waermewacht-card-editor", WaermewachtCardEditor);
  customElements.define("waermewacht-card", WaermewachtCard);
  window.customCards = window.customCards || [];
  const lang = (navigator.language || "en").slice(0, 2);
  const t = TEXT[lang] || TEXT.en;
  for (const topic of TOPICS) {
    customElements.define(`waermewacht-${topic}-card`, topicCard(topic));
    window.customCards.push({
      type: `waermewacht-${topic}-card`,
      name: `Wärmewacht ${t.topics[topic]}`,
      description: t.describe[topic],
      preview: true,
      documentationURL: "https://github.com/waermewacht/integration#karten",
    });
  }
  window.customCards.push({
    type: "waermewacht-card",
    name: "Wärmewacht",
    description: t.describe.all,
    preview: false,
    documentationURL: "https://github.com/waermewacht/integration#karten",
  });
  console.info(`%c WÄRMEWACHT %c ${CARD_VERSION} `, "color:#fff;background:#DE5E32", "color:#DE5E32");
}
