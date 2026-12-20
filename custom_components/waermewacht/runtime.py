"""Runtime of one heat pump: follows the source entities and keeps the books.

All logic lives in the pure modules (counter, runs, cycling, energy, periods,
backfill); this class feeds them with state changes, a minute tick and the
recorder statistics, stores their state and notifies the entities.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Collection, Coroutine, Iterable, Mapping
from datetime import date, datetime, time, timedelta
from functools import partial
from statistics import median
from typing import TYPE_CHECKING, Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.history import get_significant_states
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_import_statistics,
    statistics_during_period,
)
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    UnitOfEnergy,
    UnitOfPressure,
    UnitOfTemperature,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_utc_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .activity import combine, local_activity
from .averages import Mean
from .backfill import (
    COARSE_WINDOW,
    SHARED_SIGNALS,
    HourlyChanges,
    boiler_hours,
    bookable_hours,
    by_hour,
    common_hours,
    compare_on_source,
    drop_together,
    energy_between,
)
from .carnot import (
    FLOW_ONLY_NOTE_SHARE,
    SOURCE_BRINE,
    SOURCE_OUTDOOR,
    ColderDhw,
    DhwCharge,
    EfficiencyFactor,
    FactorDay,
    colder_dhw,
    efficiency_factor,
    factor_spans,
    statistics_days,
)
from .charges import (
    DISINFECTION_TEMP_C,
    Charge,
    ChargeTracker,
    DisinfectionSplit,
    disinfection_split,
    is_disinfection,
    late_window,
)
from .charges import prune as prune_charges
from .const import (
    CONF_ADD_AUX_HEAT,
    CONF_ANALYSIS_FROM,
    CONF_AUX_MILD_FROM,
    CONF_BATTERY_CHARGED_ENTITY,
    CONF_BATTERY_DISCHARGED_ENTITY,
    CONF_BOILER_EFFICIENCY,
    CONF_COMPARISON_BOILER,
    CONF_COMPARISON_EFFICIENCY,
    CONF_CRITICAL_RUN,
    CONF_DESIGN_TEMP,
    CONF_DISINFECTION_TEMP,
    CONF_EFFICIENCY_DROP,
    CONF_ELECTRICITY_BASE_PRICE,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_ENTITIES,
    CONF_FEED_IN_ENTITY,
    CONF_FEED_IN_TARIFF,
    CONF_GAS_BASE_PRICE,
    CONF_GAS_PRICE,
    CONF_GRID_IMPORT_ENTITY,
    CONF_HISTORY,
    CONF_MIN_ELECTRICITY,
    CONF_MIN_POWER,
    CONF_OIL_PRICE,
    CONF_PRICE_CHANGES,
    CONF_PV_ENTITY,
    CONF_RATED_POWER,
    CONF_ROOM_ENTITIES,
    CONF_ROOM_TARGET,
    CONF_SEASON_START,
    CONF_SHORT_RUN,
    CONF_STARTS_OFFSET,
    CONF_STARTS_PER_DAY,
    CONF_STARTS_PER_HOUR,
    CONF_TARGET_ENTITIES,
    CONF_TEMPLATE,
    CONF_VALVE_ENTITIES,
    DEFAULT_CRITICAL_RUN_MINUTES,
    DEFAULT_MIN_ELECTRICITY_KWH,
    DEFAULT_SEASON_START_MONTH,
    DEFAULT_SHORT_RUN_MINUTES,
    DEFAULT_STARTS_PER_HOUR,
    DOMAIN,
    HISTORY_DAYS,
    MAX_POWER_KW,
    SAVE_INTERVAL_SECONDS,
    STORAGE_VERSION,
)
from .costs import BOILER_EFFICIENCY_HS
from .counter import RESET_MIN_KWH, Counter, CounterEvent, to_kwh
from .curve import curve_as_dicts, daily_samples, performance_curve
from .cycling import (
    PROJECTION_DAYS,
    CycleStats,
    StartsProjection,
    StartsYear,
    activity_seconds,
    cycle_stats,
    cycling_triggers,
    diary_starts,
    heating_days_per_year,
    max_starts_per_hour,
    prune,
    season_starts_baseline,
    starts_per_year,
    starts_projection,
)
from .dated import Dated, Price, analysis_start, dated, is_set, value_at
from .day_counters import async_wrong_counters, wrong_kind
from .degree_days import DegreeDays, daily_degree_days, degree_days, year_before
from .duty import (
    MIN_CLASS_HOURS,
    DutyFigures,
    choose,
    day_classes,
    duty_figures,
    expected_continuous_below,
    hour_steps,
    runtime_minutes,
    statistics_classes,
)
from .energy import Kind, Totals, building_hours, replace_boiler
from .entity import heat_platforms, own_entities, unusable_energy_unit
from .health import (
    AUX_KWH,
    BASIS_LIFT,
    BASIS_OUTDOOR,
    CHARGE_DAYS,
    DROP_PERCENT,
    MILD_FROM,
    MIN_PREVIOUS_DAYS,
    NO_AUX,
    NOT_ANALYSED,
    BaselineDay,
    Finding,
    aux_dhw_charges,
    aux_mild_weather,
    baseline_drop,
    dhw_efficiency_drop,
    flow_only_share,
    lift_days,
    outdoor_days,
    outdoor_problem,
    pressure_days,
    pressure_drop,
    window_days,
)
from .health_extra import (
    DefrostFigures,
    OversizeFigure,
    SpreadFigure,
    ZeroFlow,
    compare_defrost_classes,
    defrost_classes,
    defrost_figures,
    flow_lph,
    flow_plausibility,
    oversizing,
    spread_figure,
    standby_rise,
)
from .heat_load import (
    CURRENT_SEASON,
    PREVIOUS_SEASON,
    HeatLoad,
    choose_season,
    heat_load,
)
from .heating_curve import FlowCurve, flow_curve
from .model import (
    ACTIVITY_PARTS,
    AUX_SIGNALS,
    BOILER_HEAT_SIGNALS,
    ELEC_SIGNALS,
    ENERGY_SIGNALS,
    FUEL_SIGNALS,
    HEAT_SIGNALS,
    Activity,
    Mode,
    Signal,
    fuel_modes,
    has_boiler,
    has_elec,
    has_heat,
    heat_missing_modes,
    heat_signal,
    total_heat_modes,
)
from .oil import OIL_PRICE_SCALE, comparison_efficiency
from .periods import Period, PeriodMarks, local_midnight, period_start
from .plausible import plausible_hours
from .power import (
    COARSE_HEAT,
    NO_DHW_SPLIT,
    NO_HOURLY_HEAT,
    NO_RUN_TIME,
    day_full_hours,
    day_hours,
    full_hours,
    power_figures,
    shares,
)
from .price_feed import PriceFeed
from .profiles import (
    EMS_ESP,
    NO_VALUE_UNAVAILABLE,
    RegistryEntry,
    Template,
    adds_aux_heat,
    find,
    parse_compressor,
)
from .report import (
    OWN_KEYS,
    by_month,
    degree_day_figures,
    degree_days_by_month,
    figures,
    late_import_signals,
    missing_rows,
    own_hour,
    own_totals,
    statistics_rows,
)
from .room_sources import (
    KIND_ROOMS,
    KIND_TARGETS,
    KIND_VALVES,
    RoomMap,
    has_target,
    resolve_rooms,
    sample_room,
    target_entities,
)
from .rooms import RoomLog
from .rooms import check as rooms_check
from .runs import (
    ACTIVITY,
    COMPRESSOR,
    Defrost,
    Run,
    RunTracker,
    defrost_aux_by_day,
    replay,
)
from .status_messages import StatusCounter
from .templates import TEMPLATES

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

MODE_OF: dict[Signal, Mode] = {
    **{s: m for m, s in HEAT_SIGNALS.items()},
    **{s: m for m, s in ELEC_SIGNALS.items()},
    **{s: m for m, s in AUX_SIGNALS.items()},
    **{s: m for m, s in BOILER_HEAT_SIGNALS.items()},
    **{s: m for m, s in FUEL_SIGNALS.items()},
}
# The boiler of a hybrid system: booked as it is, never heat pump energy.
BOILER_KIND: dict[Signal, Kind] = {
    **{s: Kind.BOILER for s in BOILER_HEAT_SIGNALS.values()},
    **{s: Kind.FUEL for s in FUEL_SIGNALS.values()},
}
# Critical runs within 24 hours from which cycling counts as conspicuous.
CRITICAL_RUNS_PER_DAY = 3
# Start of the statistics query for "everything".
EARLIEST = datetime(2000, 1, 1, tzinfo=dt_util.UTC)
# Hourly statistics of the source (Vaillant): look back for the signals to
# expect, catch up at most this far, warn when nothing new came this long.
HOURLY_LOOKBACK = timedelta(hours=48)
HOURLY_CATCH_UP = timedelta(days=10)
HOURLY_STALE = timedelta(hours=30)
# Without a compressor state, electricity this long after a heat step of a
# heat meter with decimals still counts as running (own assumption): a meter
# in 0.1 kWh steps (a Kamstrup over wM-Bus, issue #25) steps only every few
# minutes at low power while the electricity reports every few seconds;
# 0.1 kWh at 0.4 kW heat take 15 minutes. The look-back counts every hour
# with heat as running, so this stays stricter than the look-back.
DECIMAL_WINDOW = timedelta(minutes=15)
# Statistic rows above MAX_POWER_KW times this in one hour are glitches.
HOURLY_MARGIN = 1.5
# Hours left out of the statistics kept per counter for the report.
REJECTED_KEPT = 3
# Live shares per mode of common meters (hourly sources) kept this long, for
# reports and the analysis of those hours.
SHARES_DAYS = 400
# Marker among the look-back's meters: computed with the backup heater's heat.
AUX_HEAT_KEY = "add_aux_heat"
# A step back of a counter in the statistics up to this much in all is a dip
# (defrost), as in the live counter without its 10 % part: the sum of the
# statistics may restart by any amount (plausible_hours, dip_kwh).
STATISTICS_DIP_KWH = RESET_MIN_KWH
DAY = timedelta(days=1)
# Flow and return swapped (docs/GESUNDHEITSCHECK.md 4.10 d): the daily mean
# spread while heating below this, after at least an hour of heating.
SWAPPED_SPREAD_K = -1.0
SWAPPED_MIN_SECONDS = 3600.0
# Below the disinfection temperature by this much, the next rise counts
# as a new disinfection.
DISINFECTION_RELEASE_K = 5.0
# A ratio is reliable when one counter step is at most 5 % of the electricity.
RELIABLE_STEPS = 20
# Entities may appear late after a restart; issues only after this grace time.
ISSUE_GRACE = timedelta(minutes=10)
# Health check (docs/GESUNDHEITSCHECK.md, 4.10): a counter of the running
# mode that does not rise for this long is stuck; whole-kWh counters and cloud
# day values (hours late) get more time. Own assumptions with a wide margin.
STUCK_DECIMAL = timedelta(minutes=60)
STUCK_COARSE = timedelta(hours=6)
# Previous-day values move once a day: more than a day of running.
STUCK_PREVIOUS_DAY = timedelta(hours=30)
# Some sources update a counter only every few hours (Luxtronik: the
# electricity input every 2 hours, GitHub #11). The running time between
# two rises is learned per counter: a counter is stuck only after
# STUCK_LEARNED_FACTOR times its usual gap (median of the last
# RISE_GAPS_KEPT, the smallest while fewer than 3), at most STUCK_COARSE.
# Own assumptions.
STUCK_LEARNED_FACTOR = 3.0
RISE_GAPS_KEPT = 5
UNAVAILABLE_LIMIT = timedelta(minutes=60)
# Daily diary kept in the history file (about 150 bytes a day).
DIARY_DAYS = 1100
# Last rejected counter jumps with their readings, for the diagnostics.
JUMPS_KEPT = 5
# Performance curve and heat load: shortly after the start, then daily.
ANALYSIS_DELAY = timedelta(minutes=2)
ANALYSIS_HOUR = 3  # local time
# Imported sums are shifted once the own sensors have short-term statistics
# (compiled every 5 minutes), so the recorder continues from shifted sums.
ADJUST_DELAY = timedelta(minutes=15)
# Update from 0.4.4 or older: an own sensor with statistics rows up to this
# long after the setup hour was there at the setup (its first row is the
# setup hour) and had its history imported then.
SETUP_ROWS = timedelta(hours=2)
# Day values of a cloud: the electricity of a fetch waits this long for the
# heat of the same fetch (the entities update one after another), and heat
# up to SAME_FETCH before the electricity belongs to the same fetch.
PENDING_DELAY = timedelta(seconds=10)
SAME_FETCH = timedelta(seconds=30)


def _per_kwh(cents: float | None) -> float | None:
    return None if cents is None else cents / 100


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _hour(moment: datetime) -> datetime:
    """Start of the hour."""
    return moment.replace(minute=0, second=0, microsecond=0)


def _float(state: State | None) -> float | None:
    if state is None:
        return None
    try:
        return float(state.state)
    except ValueError:
        return None


class HeatPumpRuntime:
    """Books energy and runs of one heat pump."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, moved: Iterable[Signal] = ()
    ) -> None:
        """`moved`: counters whose entity changed since the books were written
        (adopt.py), for books from before counter_entities was stored."""
        self.hass = hass
        self.entry = entry
        configured = {k: v for k, v in entry.data[CONF_ENTITIES].items() if v}
        # Sensors of Wärmewacht itself are no source (an entry from before the
        # form refused them): left out, with a repair issue until removed.
        self._own = own_entities(hass, configured.values())
        self.entities: dict[Signal, str] = {
            Signal(k): v for k, v in configured.items() if v not in self._own
        }
        self._moved = frozenset(moved)
        # Energy meters ({signal: entity}) the look-back before the setup was
        # computed with; None in books from before it was stored.
        self._look_back_entities: dict[str, str] | None = None
        self._signal_of = {v: k for k, v in self.entities.items()}
        self.template: Template = TEMPLATES.get(
            entry.data.get(CONF_TEMPLATE) or "", EMS_ESP
        )
        options = entry.options
        self.min_electricity: float = options.get(
            CONF_MIN_ELECTRICITY, DEFAULT_MIN_ELECTRICITY_KWH
        )
        self.short_seconds = 60 * options.get(CONF_SHORT_RUN, DEFAULT_SHORT_RUN_MINUTES)
        self.critical_seconds = 60 * options.get(
            CONF_CRITICAL_RUN, DEFAULT_CRITICAL_RUN_MINUTES
        )
        self.starts_per_hour: int = options.get(
            CONF_STARTS_PER_HOUR, DEFAULT_STARTS_PER_HOUR
        )
        # Optional limit of starts within 24 hours (an on/off heat pump).
        per_day = options.get(CONF_STARTS_PER_DAY)
        self.starts_per_day: int | None = None if per_day is None else int(per_day)
        self.tz = dt_util.get_default_time_zone()

        # Prices are entered in ct/kWh; the cost module works in €/kWh. Each
        # with its price changes from a date on (dated.py): the options hold
        # the prices from the start.
        def dated_option(field: str, scale: float = 1.0) -> Price:
            return dated(options, field, CONF_PRICE_CHANGES, self.tz, scale)

        self.electricity_prices: Price = dated_option(CONF_ELECTRICITY_PRICE, 0.01)
        self.electricity_base_prices: Price = dated_option(CONF_ELECTRICITY_BASE_PRICE)
        # The comparison with the old boiler: gas, or oil when only an oil
        # price is set (€ per 100 l, then without a base price). The gas_*
        # names stay: the price of that boiler's fuel per kWh on Hs.
        gas_prices = dated_option(CONF_GAS_PRICE, 0.01)
        oil_prices = dated_option(CONF_OIL_PRICE, OIL_PRICE_SCALE)
        self.comparison_oil = is_set(oil_prices) and not is_set(gas_prices)
        self.gas_prices: Price = oil_prices if self.comparison_oil else gas_prices
        self.gas_base_prices: Price = (
            None if self.comparison_oil else dated_option(CONF_GAS_BASE_PRICE)
        )
        self.comparison_efficiency = comparison_efficiency(
            options.get(CONF_COMPARISON_BOILER),
            options.get(CONF_COMPARISON_EFFICIENCY),
        )
        price_changes = any(
            isinstance(p, Dated)
            for p in (
                self.electricity_prices,
                self.electricity_base_prices,
                self.gas_prices,
                self.gas_base_prices,
            )
        )
        # Price sensor (dynamic tariff): costs hour by hour from the
        # statistics, the fixed price for hours without its price. Needs the
        # recorder; without it the fixed price alone counts.
        self.price_entity: str | None = options.get(CONF_ELECTRICITY_PRICE_ENTITY)
        # Grid, PV and battery meters: own electricity at the feed-in tariff
        # (allocation.py); the grid import meter enables it.
        self.grid_entity: str | None = options.get(CONF_GRID_IMPORT_ENTITY)
        meters = {
            key: entity_id
            for key, option in (
                ("purchase", CONF_GRID_IMPORT_ENTITY),
                ("feed_in", CONF_FEED_IN_ENTITY),
                ("pv", CONF_PV_ENTITY),
                ("charged", CONF_BATTERY_CHARGED_ENTITY),
                ("discharged", CONF_BATTERY_DISCHARGED_ENTITY),
            )
            if (entity_id := options.get(option))
        }
        self.prices: PriceFeed | None = (
            PriceFeed(
                hass,
                self.price_entity,
                self.tz,
                fixed=self.electricity_prices,
                day_values=self.template.previous_day,
                meters=meters if self.grid_entity else None,
                feed_in_rate=_per_kwh(options.get(CONF_FEED_IN_TARIFF)) or 0.0,
            )
            # With price changes the hours are priced one by one too.
            if (self.price_entity or self.grid_entity or price_changes)
            and "recorder" in hass.config.components
            else None
        )
        self.design_temp: float | None = options.get(CONF_DESIGN_TEMP)
        self.aux_mild_from: float = options.get(CONF_AUX_MILD_FROM, MILD_FROM)
        # The heat meter does not see the backup heater: its electricity
        # is heat too (option, issue #25; always for a template whose heat
        # leaves the heater out). Only with a heater meter.
        self.aux_heat: bool = (
            bool(options.get(CONF_ADD_AUX_HEAT))
            or adds_aux_heat(self.template, heat_platforms(hass, self.entities))
        ) and any(s in self.entities for s in (*AUX_SIGNALS.values(), Signal.AUX_TOTAL))
        self.drop_threshold: float = options.get(CONF_EFFICIENCY_DROP, DROP_PERCENT)
        # A boiler mapped after the setup is booked from this time on (None:
        # from the setup, with the look-back before it).
        self.boiler_from: datetime | None = None
        # Hybrid system: boiler heat = fuel x efficiency (on Hs, as the gas
        # mode; costs.BOILER_EFFICIENCY_HS, docs/ENTWICKLUNG.md "Hybrid").
        self.boiler_efficiency: float = options.get(
            CONF_BOILER_EFFICIENCY, BOILER_EFFICIENCY_HS
        )
        # Activity from the activity entity and/or flags (activity.py).
        self._activity_configured = {
            s for s in (Signal.ACTIVITY, *ACTIVITY_PARTS) if s in self.entities
        }
        # Modes with a heat counter (own or the common one); without one
        # (ViCare) there are no ratios and no standby can be told, the
        # electricity counts as running.
        self.heat_modes = frozenset(m for m in Mode if has_heat(self.entities, m))
        # The activity entity showed a value that carries no activity here.
        self._activity_foreign = False
        # The local stand-in activity (ACTIVITY_LOCAL) has reported "dhw", so
        # its "heating" means space heating (activity.local_activity).
        self._local_speaks_dhw = False
        # The compressor entity's last value when it was neither on/off nor
        # a number (a status text such as "state_4"): no runs are counted.
        self._compressor_text: str | None = None
        # Health check: daily findings (memory only), their state across
        # restarts, and the minute checks of the repair issues.
        self.findings: dict[str, Finding] = {
            "standby_rise": Finding(None, NOT_ANALYSED),
            "efficiency_drop": Finding(None, NOT_ANALYSED),
            "aux_mild_weather": Finding(None, NOT_ANALYSED),
            "aux_dhw_charges": Finding(None, NOT_ANALYSED),
            "dhw_efficiency_drop": Finding(None, NOT_ANALYSED),
            "status_messages": Finding(None, NOT_ANALYSED),
            "pressure_drop": Finding(None, NOT_ANALYSED),
            "heating_curve_high": Finding(None, NOT_ANALYSED),
        }
        # Heating curve check (rooms.py): rooms resolved from their areas at
        # the start, today's means in the live file, days in the diary.
        # The options as stored: entity ids, or targets with devices, areas,
        # floors and labels, expanded when the rooms are resolved.
        self.room_option = options.get(CONF_ROOM_ENTITIES)
        self.valve_option = options.get(CONF_VALVE_ENTITIES)
        self.target_option = options.get(CONF_TARGET_ENTITIES)
        self.room_entities = has_target(self.room_option)
        self.room_target: float | None = options.get(CONF_ROOM_TARGET)
        self.room_map = RoomMap()
        self.room_log = RoomLog()
        # Entries of status texts without a mode per day (status_messages.py),
        # in the live file.
        self.status = StatusCounter()
        self._efficiency_on = False
        self._stuck_seconds: dict[str, float] = {}  # running time without rise
        # Running time between the last rises per counter (seconds).
        self._rise_gaps: dict[str, list[float]] = {}
        self._unavailable_since: dict[str, datetime] = {}
        self._last_tick: datetime | None = None
        self.outdoor = Mean()  # outdoor temperature today, for the diary
        # Outdoor temperature while the compressor heats, today (sink and
        # source of the Carnot efficiency factor, carnot.py).
        self.outdoor_heating = Mean()
        # The brine while the compressor heats, today (Signal.SOURCE_TEMP:
        # the Carnot source instead of the outdoor temperature).
        self.source_heating = Mean()
        # Outdoor mean per UTC hour of today and yesterday (classes of the
        # diary, duty.py); the run time per class of the analysis.
        self.outdoor_hourly: dict[datetime, Mean] = {}
        self.duty: dict[str, Any] = {}
        # Carnot efficiency factor while heating: season, month, previous
        # season (daily analysis, from the diary).
        self.efficiency_factors: dict[str, EfficiencyFactor] = {}
        # Hot water k kelvin colder (carnot.colder_dhw), daily analysis.
        self.colder_dhw: ColderDhw | None = None
        # Figures of the daily analysis (health_extra.py) and the data sheet.
        self.rated_power: float | None = options.get(CONF_RATED_POWER)
        self.min_power: float | None = options.get(CONF_MIN_POWER)
        self.spread_7d: SpreadFigure | None = None
        self.oversize: OversizeFigure | None = None
        self.defrost_week: DefrostFigures | None = None
        # Defrosts per run hour per outdoor class, against the previous season.
        self.defrost_classes: list[dict[str, Any]] = []
        # Flow rate while the compressor heats (l/h), today; the daily verdict
        # on its plausibility (evidence while implausible) and the heating
        # time with a flow of 0.
        self.flow_rate = Mean()
        self._flow_rate_lph: float | None = None
        self._flow_verdict: dict[str, Any] | None = None
        self._zero_flow = ZeroFlow()
        # Daily verdict on the spread (None: not enough heating yet); kept,
        # because the repair issue is rebuilt from it after a restart.
        self._swapped: float | None = None
        self.diary: list[dict[str, Any]] = []
        # Hot water charges (charges.py): finished ones in the history file,
        # the running one in the live file; disinfection from the storage
        # temperature alone.
        self.disinfection_temp: float = options.get(
            CONF_DISINFECTION_TEMP, DISINFECTION_TEMP_C
        )
        self.charges: list[Charge] = []
        self.charge_tracker = ChargeTracker()
        self.last_disinfection: datetime | None = None
        self._hot = False
        self._dhw_temp: float | None = None
        # Performance curves (current and previous season) and heat load of
        # the last complete season or, without a usable one, of the current
        # season so far (heat_load_season); recomputed daily, in memory only.
        self.curves: dict[str, list[dict[str, Any]]] = {}
        self.curve_starts: dict[str, datetime] = {}
        self.heat_load: HeatLoad | None = None
        self.heat_load_window: tuple[datetime, datetime] | None = None
        self.heat_load_season: str | None = None  # heat_load.PREVIOUS_SEASON, …
        # Degree days G20/15 of the current season up to yesterday, and the
        # heat per degree day of the previous season for comparison.
        self.degree_days: DegreeDays | None = None
        # Counter of starts at the start of the season (or the earliest
        # value in the statistics), for "Starts season".
        self.starts_baseline: tuple[int, datetime] | None = None
        # First counter value seen this season, for a counter without
        # statistics (no state class): entity id, value, time.
        self._starts_seen: tuple[str, int, datetime] | None = None
        # For "Starts per year" (daily analysis, in memory only): the start
        # counter 12 months ago from its statistics, and the heating days of
        # the last 12 months with the heating limit they were counted at.
        self.starts_year_ago: tuple[int, datetime] | None = None
        self.heating_days_year: tuple[int, float] | None = None
        # Flow temperature over outdoor temperature (heating_curve.py), the
        # current and the previous season.
        self.flow_curves: dict[str, FlowCurve] = {}
        self.degree_days_previous: DegreeDays | None = None
        self.degree_days_same_period: DegreeDays | None = None
        self.analysed_at: datetime | None = None
        # First hour with data since the previous season (daily analysis):
        # base prices count from there (costs.compare_costs). Stored, so a
        # restart does not count them from the period start until the
        # analysis has run again (waermewacht/integration#14).
        self.data_from: datetime | None = None
        self._data_from_known = False
        self._analysis_day: date | None = None
        self._counter_check_day: date | None = None  # last check of counter kinds
        self._analysing = False
        day_tz = None
        if self.template.day_values:
            day_tz = self.template.day_timezone or self.tz
        # Energy signals; booked from state changes (counters) or, for
        # sources that write hourly statistics themselves, hour by hour.
        self.hourly = self.template.hourly_statistics
        self._energy = [s for s in ENERGY_SIGNALS if s in self.entities]
        self.counters = (
            {}
            if self.hourly
            else {
                s: Counter(
                    max_kw=MAX_POWER_KW,
                    day_tz=None if s in BOILER_KIND else day_tz,
                    previous_day=self.template.previous_day and s not in BOILER_KIND,
                )
                for s in self._energy
            }
        )
        self._statistic_ids = self._source_statistic_ids()
        # Hourly sources with a common heat or electricity meter of their own
        # (Vaillant with a heat meter, issue #25): the statistics hold no
        # activity, so the meters are watched live per mode (backfill,
        # ModeShares). Set at the start, when the activity is known.
        self._shared: list[Signal] = []
        self._shared_last: dict[Signal, float] = {}
        self._shares_from: datetime | None = None
        self.mode_shares: dict[datetime, dict[Signal, dict[Mode, float]]] = {}
        self.booked_until: datetime | None = None  # hourly: next hour to book
        # Hourly: end of the backfill, the boundary of the history import.
        self.backfill_until: datetime | None = None
        self._booking = False
        self._mapping_ok = True
        self.tracker = RunTracker()
        self.totals = Totals()
        # The options form stores the month as text ("7").
        self.marks = PeriodMarks(
            self.tz, int(options.get(CONF_SEASON_START, DEFAULT_SEASON_START_MONTH))
        )
        # Analyses afresh from this local midnight (option, issue #10).
        self.analysis_from = analysis_start(options.get(CONF_ANALYSIS_FROM), self.tz)
        self.runs: list[Run] = []
        self.defrosts: list[Defrost] = []
        # Times without a known compressor state longer than the gap
        # tolerance (start, end), kept as long as the runs.
        self.gaps: list[tuple[datetime, datetime]] = []
        self.own_starts = 0  # observed starts since setup
        # Starts before the setup (or a correction), entered as a total in
        # the options; only without a start counter of the heat pump.
        self.starts_offset = int(options.get(CONF_STARTS_OFFSET, 0))
        self.spread = Mean()  # flow minus return, compressor heating, today
        self.flow = Mean()  # flow temperature, compressor heating, today
        self.since: datetime | None = None  # first setup
        # The past is in the own sensors' statistics: the setup import ran,
        # the sensors handled since (once each: imported, left alone or
        # nothing to import), and the imported sums still to shift (first
        # imported hour, its sum, energy to add; see _async_adjust_history).
        self.history_imported = False
        self.history_done: set[str] = set()
        # The hours missing between the rows of imports before 0.4.6 are
        # filled (once), and how many per own sensor.
        self.history_dense = False
        self.history_gaps_filled: dict[str, int] = {}
        self._filling = False
        self.history_shift: dict[str, tuple[datetime, float, float]] = {}
        # Update from 0.4.4 or older: one flag for the entry, the sensors
        # handled then are told by their statistics (_async_import_late).
        self._history_migrate = False
        self._legacy_unshifted = False
        self._adjusting = False
        self.events: dict[str, int] = {}  # counter events, unknown units (diagnostics)
        # Latest hours left out of the statistics per counter (report). Not
        # stored; the next read of the statistics finds them again.
        self.rejected_hours: dict[str, list[datetime]] = {}
        # Every hour left out so far per counter (events count each once).
        self.rejected_seen: dict[str, set[datetime]] = {}
        # Readings around the last jumps: show whether a source caught up or
        # glitched (diagnostics).
        self.jumps: list[dict[str, Any]] = []
        # Counters seen with decimals; the others count in whole kWh.
        self.decimal: set[Signal] = set()
        self._started_at = dt_util.utcnow()
        self._issues: dict[str, str] = {}  # issue id -> placeholder text
        self._flow_temp: float | None = None
        self._return_temp: float | None = None
        self._sample_at: datetime | None = None
        self._sampling = False
        self._mode_seen: dict[Mode, datetime] = {}
        self._heat_at: dict[Mode, datetime] = {}
        # Electricity of day values waiting for the heat of its fetch.
        self._pending: list[tuple[Mode, float, datetime]] = []
        # Two files (SD cards): a small live file (counters, totals, marks)
        # every few minutes when changed, and the run history (up to 40 days
        # of runs and defrosts) only when a run ends and at midnight.
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._history_store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.history"
        )
        self._dirty = False
        self._history_dirty = False
        self._saved_at: datetime | None = None
        self._listeners: list[CALLBACK_TYPE] = []
        # Own tasks -> cancel on stop (False: a write, awaited instead).
        self._tasks: dict[asyncio.Task, bool] = {}
        self._stopped = False
        self._unsubscribe: list[CALLBACK_TYPE] = []

    # Lifecycle.

    async def async_start(self) -> None:
        """Restore or backfill, read current states, start listening."""
        now = dt_util.utcnow()
        if self.hourly and self.has_activity:
            self._shared = [
                s
                for s in SHARED_SIGNALS
                if s in self.entities and self._statistic_ids.get(s) == self.entities[s]
            ]
            # Watched from the first full hour on: a share of part of an hour
            # would split all of it.
            self._shares_from = _hour(now) + timedelta(hours=1)
        history = None
        if data := await self._store.async_load():
            self._restore(data)
            history = await self._history_store.async_load()
            if self.marks.stored_season_month not in (None, self.marks.season_month):
                await self._async_rebase(Period.SEASON, now)
            if Period.YEAR not in self.marks.marks:
                # Update from 0.1.0b3: the calendar year (season of cooling).
                await self._async_rebase(Period.YEAR, now)
            if self._look_back_entities is None:
                # Older books: the meters of now (the button covers the rest).
                self._look_back_entities = self._energy_entities()
                self._dirty = True
            elif self._look_back_entities != self._energy_entities():
                self.spawn(self._async_look_back_new_meters(), "look_back")
        else:
            self.since = now
            await self._async_backfill(now)
            self._look_back_entities = self._energy_entities()
            self._dirty = True
        if history is not None:
            self._restore_history(history)
            if self.tracker.observed_since is None and self.runs:
                # Books of 0.4.5 and older: observed at least since the
                # earliest run kept.
                self.tracker.observed_since = min(r.start for r in self.runs)
                self._dirty = True
        else:
            # First setup, or an update from 0.1.0b1 (runs in the live file):
            # rebuild runs and defrosts from the recorded states.
            if not await self._async_backfill_runs(now) and data and "runs" in data:
                self._restore_history(data)
            self._history_dirty = True
        self.marks.rollover(now, self.totals)
        if self.room_entities:
            self.room_map = resolve_rooms(
                self.hass,
                target_entities(self.hass, self.room_option, KIND_ROOMS),
                target_entities(self.hass, self.valve_option, KIND_VALVES),
                target_entities(self.hass, self.target_option, KIND_TARGETS),
            )
            self._judge_rooms()
        if self.hourly:
            self._mapping_ok = self._mapping_still_fits()
        if self.has_charges:
            self._update_charge_finding(now)
        if self.status.since is None:
            self.status.since = now.astimezone(self.tz).date()
            self._dirty = True
        for entity_id in sorted(self._signal_of):
            if state := self.hass.states.get(entity_id):
                # A counter value is dated by its own change: a cloud day value
                # of yesterday must not count as today's after a restart.
                counter = self._signal_of[entity_id] in self.counters
                self._handle(entity_id, state, state.last_updated if counter else now)
        self._update_status_finding(now)
        self._unsubscribe = [
            async_track_state_change_event(
                self.hass, sorted(self._signal_of), self._on_state_change
            ),
            async_track_utc_time_change(self.hass, self._on_tick, second=0),
        ]
        await self.async_save()

    async def async_stop(self) -> None:
        self._stopped = True
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe = []
        # No task of this runtime may outlive it: an analysis would set
        # repair issues of an unloaded (or removed) entry, a late write
        # would follow the final save. Writes finish, the rest is cancelled.
        tasks = list(self._tasks.items())
        for task, cancel in tasks:
            if cancel:
                task.cancel()
        if tasks:
            await asyncio.gather(*(task for task, _ in tasks), return_exceptions=True)
        self._resolve_pending(dt_util.utcnow(), final=True)
        await self.async_save()

    @callback
    def spawn(
        self,
        job: Coroutine[Any, Any, Any],
        name: str,
        *,
        cancel: bool = True,
        background: bool = False,
    ) -> None:
        """Run `job` as a task of this runtime (see async_stop); after the
        stop it does not run at all. A background task (long, once) is not
        waited for by Home Assistant's own task tracking."""
        if self._stopped:
            job.close()
            return
        task = (
            self.entry.async_create_background_task(
                self.hass, job, f"waermewacht_{name}"
            )
            if background
            else self.hass.async_create_task(job, f"waermewacht_{name}")
        )
        self._tasks[task] = cancel
        task.add_done_callback(lambda done: self._tasks.pop(done, None))

    async def async_remove(self) -> None:
        await self._store.async_remove()
        await self._history_store.async_remove()

    @callback
    def follow_rename(self, old: str, new: str) -> None:
        """A source entity was renamed; the entry reloads shortly.

        Until then statistics are read under the new id, and the books
        written on unload name it: verdicts and the seen starts are kept
        instead of being dropped as made for another entity.
        """
        for mapping in (self.entities, self._statistic_ids):
            for signal, entity_id in mapping.items():
                if entity_id == old:
                    mapping[signal] = new
        self._signal_of = {v: k for k, v in self.entities.items()}
        if self._look_back_entities is not None:
            self._look_back_entities = {
                k: new if v == old else v for k, v in self._look_back_entities.items()
            }
        if self._starts_seen and self._starts_seen[0] == old:
            self._starts_seen = (new, *self._starts_seen[1:])
        self._dirty = True

    @callback
    def add_listener(self, listener: CALLBACK_TYPE) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    # Backfill from the long-term statistics (first setup only).

    async def _async_backfill(self, now: datetime) -> None:
        hourly: HourlyChanges = {}
        # Previous-day values: Home Assistant's statistics of the source book
        # a day in the hour after midnight, a higher next day only as the
        # difference: no look back.
        if "recorder" in self.hass.config.components and not self.template.previous_day:
            try:
                hourly = await self._async_source_hours(EARLIEST, now)
            except Exception:  # never block the setup
                _LOGGER.exception("Reading the statistics for the backfill failed")
        until = now
        if self.hourly:
            # Hours the source has not written completely yet are booked by
            # the tick, into the period they belong to; which series to wait
            # for is judged from the last 48 hours, as the tick does.
            window = _hour(now) - HOURLY_LOOKBACK
            recent = {
                s: {h: v for h, v in values.items() if h >= window}
                for s, values in hourly.items()
            }
            _, until = bookable_hours(recent, window, _hour(now))
            self.booked_until = until
            self.backfill_until = until
        self.marks.initialize(
            now,
            lambda start: energy_between(
                hourly,
                start,
                until,
                self.heat_modes,
                self.template.heat_includes_electricity,
                self.mode_shares,
                aux_heat=self.aux_heat,
            ),
        )

    async def _async_backfill_runs(self, now: datetime) -> bool:
        """Runs and defrosts of the recorded history (about 10 days)."""
        compressor = self.entities.get(Signal.COMPRESSOR)
        if compressor is None or "recorder" not in self.hass.config.components:
            return False
        parts = {self.entities[s]: s for s in self._activity_configured}
        ids = [compressor, *sorted(parts)]
        try:
            states = await get_instance(self.hass).async_add_executor_job(
                partial(
                    get_significant_states,
                    self.hass,
                    now - timedelta(days=HISTORY_DAYS),
                    now,
                    ids,
                    significant_changes_only=False,
                    no_attributes=True,
                )
            )
        except Exception:  # never block the setup
            _LOGGER.exception("Reading the state history for the runs failed")
            return False
        events: list[tuple[datetime, str, bool | Activity | None]] = []
        switches = [
            (state.last_updated, parse_compressor(state.state))
            for state in states.get(compressor, [])
            if isinstance(state, State)
        ]
        events.extend((at, COMPRESSOR, on) for at, on in switches)
        # The activity at each change of one of its entities (with flags
        # only also at each compressor switch, see activity.combine).
        changes: list[tuple[datetime, Signal | None, str | None]] = [
            (state.last_updated, parts[entity_id], state.state)
            for entity_id in parts
            for state in states.get(entity_id, [])
            if isinstance(state, State)
        ]
        if self._activity_needs_compressor:
            # An unknown compressor state keeps the last known one (RunTracker).
            changes.extend(
                (at, None, "on" if on else "off")
                for at, on in switches
                if on is not None
            )
        current: dict[Signal, str | None] = {}
        running: bool | None = None
        for at, signal, raw in sorted(changes, key=lambda c: c[0]):
            if signal is None:
                running = raw == "on"
            else:
                current[signal] = raw
            events.append((at, ACTIVITY, self._activity_of(current, running)))
        if not events:
            return False
        self.tracker, self.runs, self.defrosts = replay(events)
        self.gaps = self.tracker.take_gaps()
        return True

    async def async_import_history(self) -> None:
        """Write the past into the statistics of the own energy sensors, once
        per sensor, so statistics cards show the months before the setup too.

        At the setup: the hours before it, for every sensor there
        (_async_import_setup). A sensor that appears later (a meter added
        under Reconfigure) gets its past when it appears
        (_async_import_late). Only hours before the first row Home Assistant
        recorded itself are written, with sums ending at 0 where its own sum
        starts (report.statistics_rows); the sums are shifted once later
        (_async_adjust_history). A sensor that already has rows from before
        the setup is left alone.
        """
        if self.since is None or "recorder" not in self.hass.config.components:
            return
        ids = self._own_ids()
        if self.template.previous_day:
            # No usable source statistics (see _async_backfill).
            self.history_imported = True
            self.history_done.update(ids)
            self._history_migrate = self._legacy_unshifted = False
            self._dirty = True
            return
        if not self.history_imported:
            await self._async_import_setup(ids)
            return
        if waiting := {k: v for k, v in ids.items() if k not in self.history_done}:
            await self._async_import_late(waiting)
        elif self._history_migrate:
            self._history_migrate = self._legacy_unshifted = False
            self._dirty = True

    async def _async_import_setup(self, ids: dict[str, str]) -> None:
        """The hours before the setup, for the sensors there at the setup."""
        # One attempt, also on failure: never run twice into the same rows.
        self.history_imported = True
        self.history_done.update(ids)
        self._dirty = True
        before = self._history_end()
        try:
            recorded = await self.async_hourly(set(ids.values()), EARLIEST, before)
            hours = by_hour(
                await self._async_source_hours(EARLIEST, before),
                self.heat_modes,
                self.template.heat_includes_electricity,
                self.mode_shares,
                aux_heat=self.aux_heat,
            )
        except Exception:  # never block the setup
            _LOGGER.exception("Reading the statistics for the history import failed")
            return
        # Rows up to the setup hour, where Home Assistant's own rows begin
        # (hourly statistics end the energy earlier, at backfill_until: the
        # hours between carry the sum, their energy is booked later).
        dense_end = max(before, _hour(self.since))
        rows, totals = statistics_rows(hours, dense_end), own_totals(hours)
        for key, entity_id in ids.items():
            if recorded.get(entity_id) or not rows.get(key):
                continue
            self._write_history(key, entity_id, rows[key], totals[key])
        _LOGGER.debug("Imported the statistics before %s for %s", before, ids)

    async def _async_import_late(self, waiting: dict[str, str]) -> None:
        """Sensors not handled yet: they appeared after the setup.

        Such a sensor's state counts from when it appeared (a new meter
        starts at its first reading), Home Assistant's sum from its first
        row. Its past is the time before the setup and the time between the
        setup and its appearance: the hours before its first own row, from
        the meters only it counts (report.late_import_signals; standby and
        electricity split off a common meter were counted by other sensors
        and get nothing). A sensor with rows from before the setup is left
        alone (another history under its id). Update from 0.4.4 or older
        (one flag for the entry): a sensor with rows up to shortly after the
        setup hour was there at the setup and handled then.
        """
        migrate = self._history_migrate
        setup = _hour(self.since or EARLIEST)
        # Only sensors that are there now: one left from a removed meter
        # (restored, no state) waits until it is there again; a disabled one
        # until it is enabled (the entry reloads then).
        shown = {
            key: entity_id
            for key, entity_id in waiting.items()
            if (state := self.hass.states.get(entity_id)) is not None
            and not state.attributes.get("restored")
        }
        ids = set(waiting.values() if migrate else shown.values())
        try:
            # The few rows around the setup first, so that the imported rows
            # of the sensors there at the setup are read only where needed.
            earlier = (
                await self._async_first_rows(ids, setup, setup + SETUP_ROWS)
                if migrate
                else {}
            )
            earlier |= await self._async_first_rows(ids - set(earlier), EARLIEST, setup)
            first = await self._async_first_rows(
                set(shown.values()) - set(earlier),
                setup,
                dt_util.utcnow() + timedelta(hours=1),
            )
        except Exception:  # never block the setup; the next start tries again
            _LOGGER.exception("Reading the statistics for the history import failed")
            return
        handled = {k: v for k, v in waiting.items() if v in earlier}
        # One attempt, also on failure: never run twice into the same rows.
        self.history_done.update(handled)
        self.history_done.update(shown)
        self._history_migrate = False
        self._dirty = True
        if migrate and self._legacy_unshifted:
            await self._async_legacy_shift(handled)
        for key, entity_id in shown.items():
            if entity_id in earlier:
                continue
            if not (signals := late_import_signals(key, self.entities)):
                continue
            end = self._late_end(first.get(entity_id))
            try:
                hours = by_hour(
                    await self._async_source_hours(EARLIEST, end, signals),
                    self.heat_modes,
                    self.template.heat_includes_electricity,
                    self.mode_shares,
                    aux_heat=self.aux_heat,
                )
            except Exception:  # never block the setup
                _LOGGER.exception("Reading the statistics of %s failed", key)
                continue
            # Rows up to its first own row (hourly statistics end the energy
            # HOURLY_LOOKBACK before it), so no hour is missing in between.
            first_row = first.get(entity_id)
            dense_end = max(end, first_row) if first_row else end
            if rows := statistics_rows(hours, dense_end).get(key):
                self._write_history(key, entity_id, rows, own_totals(hours)[key])
                _LOGGER.info(
                    "%s: imported the statistics of %s before %s",
                    self.entry.title,
                    entity_id,
                    end,
                )

    def _late_end(self, first_row: datetime | None) -> datetime:
        """End of the hours written for a sensor that appeared after the
        setup: its first own row, else the hour this start began (its state
        counts from then). Hourly statistics are booked late, up to
        HOURLY_LOOKBACK back: before its first row by that much, else from
        where the booking continues."""
        started = _hour(self._started_at)
        if self.hourly:
            if first_row is not None:
                return first_row - HOURLY_LOOKBACK
            return min(self.booked_until or started, started)
        return started if first_row is None else min(first_row, started)

    async def _async_first_rows(
        self, entity_ids: set[str], start: datetime, end: datetime
    ) -> dict[str, datetime]:
        """Start of the first hourly statistics row in [start, end) of each
        entity that has one."""
        if not entity_ids or start >= end:
            return {}
        rows = await get_instance(self.hass).async_add_executor_job(
            partial(
                statistics_during_period,
                self.hass,
                start,
                end,
                entity_ids,
                "hour",
                None,
                {"sum"},
            )
        )
        first: dict[str, datetime] = {}
        for entity_id, entity_rows in rows.items():
            if entity_rows:
                at = entity_rows[0]["start"]
                first[entity_id] = (
                    at if isinstance(at, datetime) else dt_util.utc_from_timestamp(at)
                )
        return first

    async def _async_legacy_shift(self, handled: dict[str, str]) -> None:
        """Update from 0.4.4 or older within 15 minutes of the setup: the
        sums imported then are not shifted yet. Their rows as computed then
        (the hours before the setup, all meters)."""
        self._legacy_unshifted = False
        try:
            hours = by_hour(
                await self._async_source_hours(EARLIEST, self._history_end()),
                self.heat_modes,
                self.template.heat_includes_electricity,
                self.mode_shares,
                aux_heat=self.aux_heat,
            )
        except Exception:  # the first bar then stays negative
            _LOGGER.exception("Reading the statistics for the shift failed")
            return
        rows, totals = statistics_rows(hours), own_totals(hours)
        for key in handled:
            if rows.get(key):
                hour, imported_sum = rows[key][0]
                self.history_shift[key] = (hour, imported_sum, totals[key])

    def _write_history(
        self,
        key: str,
        entity_id: str,
        rows: list[tuple[datetime, float]],
        total: float,
    ) -> None:
        """Import `rows` (hour, sum) into the statistics of `entity_id`, and
        remember the shift by `total` for _async_adjust_history."""
        self._import_rows(entity_id, rows)
        self.history_shift[key] = (rows[0][0], rows[0][1], total)
        self._dirty = True

    def _import_rows(self, entity_id: str, rows: list[tuple[datetime, float]]) -> None:
        """Hourly sums into the statistics of an own energy sensor."""
        metadata = StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=None,
            source="recorder",
            statistic_id=entity_id,
            unit_class="energy",
            unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        )
        async_import_statistics(
            self.hass,
            metadata,
            [StatisticData(start=hour, sum=kwh) for hour, kwh in rows],
        )

    async def _async_fill_history_gaps(self) -> None:
        """Once (update to 0.4.6): rows for the hours missing between the
        hourly rows of the own energy sensors, with the sum of the row before.

        Imports before 0.4.6 wrote only hours with energy. Home Assistant's
        sums over a calendar period start from the row just before it; a
        missing row there lost the first change of the period (statistics
        cards per month or year). Only missing hours are inserted, no sum
        changes; a second run finds nothing. Hours missing while Home
        Assistant was off get the same rows (no energy booked in them).
        """
        self._filling = True
        until = _hour(self._started_at)
        filled: dict[str, int] = {}
        try:
            for key, entity_id in self._own_ids().items():
                found = await get_instance(self.hass).async_add_executor_job(
                    partial(
                        statistics_during_period,
                        self.hass,
                        EARLIEST,
                        until,
                        {entity_id},
                        "hour",
                        None,
                        {"sum"},
                    )
                )
                rows = [
                    (
                        r["start"]
                        if isinstance(r["start"], datetime)
                        else dt_util.utc_from_timestamp(r["start"]),
                        r["sum"],
                    )
                    for r in found.get(entity_id, [])
                    if r.get("sum") is not None
                ]
                if missing := missing_rows(rows):
                    self._import_rows(entity_id, missing)
                    filled[key] = len(missing)
        except Exception:  # never block; the next start tries again
            _LOGGER.exception("Filling the hours missing in the statistics failed")
            return
        finally:
            self._filling = False
        self.history_dense = True
        self.history_gaps_filled = filled
        self._dirty = True
        if filled:
            _LOGGER.info(
                "%s: added %s hourly rows missing in the statistics (%s)",
                self.entry.title,
                sum(filled.values()),
                ", ".join(f"{k} {n}" for k, n in sorted(filled.items())),
            )

    @property
    def history_adjusted(self) -> bool:
        """Whether every imported sum is shifted."""
        return not self.history_shift

    def _history_end(self) -> datetime:
        """End of the hours written before the setup: the setup hour, or for
        hourly statistics the end of the backfill (later hours are booked)."""
        assert self.since is not None
        if self.hourly and self.backfill_until is not None:
            return self.backfill_until
        return _hour(self.since)

    def _own_ids(self) -> dict[str, str]:
        registry = er.async_get(self.hass)
        return {
            key: entity_id
            for key in OWN_KEYS
            if (
                entity_id := registry.async_get_entity_id(
                    "sensor", DOMAIN, f"{self.entry.entry_id}_{key}"
                )
            )
        }

    async def _async_adjust_history(self) -> None:
        """Shift the imported sums up by the imported energy, once per sensor.

        Home Assistant takes the change of a sensor's earliest row against 0:
        imported sums ending at 0 would show the whole past as one negative
        step in the first hour. Shifted, the sum starts at 0 and every
        change stays the same. Only a sensor whose earliest row is exactly
        the first imported one is shifted (never twice, never other data).
        """
        self._adjusting = True
        pending = dict(self.history_shift)
        try:
            ids = self._own_ids()
            for key, (hour, imported_sum, total) in pending.items():
                if (entity_id := ids.get(key)) is None:
                    continue
                rows = await get_instance(self.hass).async_add_executor_job(
                    partial(
                        statistics_during_period,
                        self.hass,
                        EARLIEST,
                        hour + timedelta(hours=1),
                        {entity_id},
                        "hour",
                        None,
                        {"sum"},
                    )
                )
                if not (found := rows.get(entity_id)):
                    continue
                row = found[0]
                start = row["start"]
                if not isinstance(start, datetime):
                    start = dt_util.utc_from_timestamp(start)
                recorded_sum = row.get("sum")
                if (
                    start != hour
                    or recorded_sum is None
                    or abs(recorded_sum - imported_sum) > 0.01
                ):
                    continue
                get_instance(self.hass).async_adjust_statistics(
                    entity_id, hour, total, UnitOfEnergy.KILO_WATT_HOUR
                )
        except Exception:  # keep running; the first bar then stays negative
            _LOGGER.exception("Shifting the imported statistics failed")
        finally:
            # One attempt: never shift twice. Imports since stay pending.
            for key in pending:
                self.history_shift.pop(key, None)
            self._adjusting = False
            self._dirty = True

    async def async_outdoor_hours(
        self, start: datetime, end: datetime
    ) -> dict[datetime, float]:
        """Hourly mean outdoor temperature from the long-term statistics."""
        return await self._async_mean_hours(Signal.OUTDOOR_TEMP, start, end)

    async def _async_mean_hours(
        self, signal: Signal, start: datetime, end: datetime
    ) -> dict[datetime, float]:
        """Hourly means of a temperature from the long-term statistics."""
        return (await self._async_means((signal,), start, end)).get(signal, {})

    async def _async_means(
        self,
        signals: tuple[Signal, ...],
        start: datetime,
        end: datetime,
        changes: tuple[Signal, ...] = (),
    ) -> dict[Signal, dict[datetime, float]]:
        """Hourly means of several temperatures, and the hourly change of
        the counters in `changes`, in one statistics query. A counter without
        a sum (state class measurement, P1P2MQTT's hours) has no change: its
        step of the hourly maximum stands in (hour_steps)."""
        ids = {
            s: e
            for s in (*signals, *changes)
            if (e := self.entities.get(s)) is not None
        }
        if not ids or start >= end:
            return {}
        rows = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            start,
            end,
            set(ids.values()),
            "hour",
            {"temperature": UnitOfTemperature.CELSIUS},
            {"mean", "change", "max"} if changes else {"mean"},
        )
        result: dict[Signal, dict[datetime, float]] = {}
        for signal, entity_id in ids.items():
            field = "change" if signal in changes else "mean"
            values = result.setdefault(signal, {})
            highest: dict[datetime, float] = {}
            for row in rows.get(entity_id, []):
                hour = row["start"]
                if not isinstance(hour, datetime):
                    hour = dt_util.utc_from_timestamp(hour)
                if (value := row.get(field)) is not None:
                    values[hour] = value
                elif signal in changes and (top := row.get("max")) is not None:
                    highest[hour] = top
            if signal in changes and not values and highest:
                values.update(hour_steps(highest))
        return result

    def _boiler_entities(self) -> dict[str, str]:
        """The boiler's mapped entities (a change starts boiler_from anew)."""
        return {s.value: self.entities[s] for s in BOILER_KIND if s in self.entities}

    @property
    def has_boiler(self) -> bool:
        """A hybrid system: boiler heat or boiler fuel is mapped."""
        return has_boiler(self.entities)

    @property
    def fuel_modes(self) -> frozenset[Mode]:
        """Modes whose boiler heat is fuel x efficiency (no heat counter)."""
        return fuel_modes(self.entities)

    async def async_building_hours(
        self, hours: dict[datetime, Totals], start: datetime, end: datetime
    ) -> dict[datetime, Totals]:
        """`hours` with the boiler's heat in the heat of each mode; unchanged
        without a boiler. For the building's figures only, never ratios.

        The boiler comes from the statistics of its own counters, not from
        the own sensors: those start only when the boiler was mapped, the
        building's figures need it for the whole window.
        """
        if not self.has_boiler:
            return hours
        signals = [s for s in self._energy if s in BOILER_KIND]
        try:
            source = await self._async_source_hours(start, end, signals)
        except Exception:  # keep the own sensors' boiler, never block
            _LOGGER.exception("Reading the boiler's statistics failed")
        else:
            hours = replace_boiler(hours, boiler_hours(source))
        return building_hours(hours, self.boiler_efficiency, self.fuel_modes)

    async def async_analysis_data(
        self, start: datetime, end: datetime
    ) -> tuple[dict[datetime, Totals], dict[datetime, float]]:
        """Hourly energy (standby apart) and outdoor means of [start, end)."""
        return await self._async_hours(start, end), await self.async_outdoor_hours(
            start, end
        )

    @property
    def carnot_source(self) -> str:
        """Source of the Carnot figures (carnot.py): the brine when mapped."""
        return SOURCE_BRINE if Signal.SOURCE_TEMP in self.entities else SOURCE_OUTDOOR

    def _efficiency_factors(
        self,
        now: datetime,
        current: datetime,
        previous: datetime,
        statistics: dict[date, FactorDay | str],
    ) -> dict[str, EfficiencyFactor]:
        """Carnot efficiency factor of the season and the month so far, the
        previous season and the winters (complete days, carnot.py)."""
        yesterday = now.astimezone(self.tz).date() - timedelta(days=1)
        month = period_start(Period.MONTH, now, self.tz, self.marks.season_month)
        assert month is not None
        local = lambda at: at.astimezone(self.tz).date()  # noqa: E731
        spans = factor_spans(local(current), local(previous), local(month), yesterday)
        return {
            name: efficiency_factor(
                self.analysis_diary(),
                first,
                last,
                min_days=min_days,
                min_electricity=self.min_electricity,
                statistics=statistics,
                source_signal=self.carnot_source,
            )
            for name, (first, last, min_days) in spans.items()
        }

    def _duty(
        self,
        now: datetime,
        current: datetime,
        previous: datetime,
        temps: dict[Signal, dict[datetime, float]],
        outdoor: dict[datetime, float],
    ) -> dict[str, Any]:
        """Run time per outdoor class of the current and the previous season
        (duty.py): the diary's classes, for older days the counters."""
        statistics: dict[date, dict[str, list[float]]] = {}
        # A start counter is optional: without it the look-back gives the
        # share, not the starts (P1P2MQTT counts all modes' starts only).
        if (minutes := self._runtime_minutes(temps)) is not None:
            statistics = statistics_classes(
                minutes,
                temps.get(Signal.STARTS_HEATING, {})
                if Signal.STARTS_HEATING in self.entities
                else None,
                outdoor,
                self.tz,
            )
        yesterday = now.astimezone(self.tz).date() - timedelta(days=1)
        local = lambda at: at.astimezone(self.tz).date()  # noqa: E731
        short_minutes = self.short_seconds / 60
        seasons: dict[str, DutyFigures] = {
            "current": duty_figures(
                self.analysis_diary(),
                local(current),
                yesterday,
                short_minutes=short_minutes,
                statistics=statistics,
            ),
            "previous": duty_figures(
                self.analysis_diary(),
                local(previous),
                local(current) - timedelta(days=1),
                short_minutes=short_minutes,
                statistics=statistics,
            ),
        }
        load = self.heat_load
        return {
            **seasons,
            "season": choose(seasons["previous"], seasons["current"]),
            "expected_continuous_below": None
            if load is None or not (load.sufficient or load.preliminary)
            else expected_continuous_below(
                load.heating_limit, load.slope_kw_per_k, self.min_power
            ),
            "short_run_minutes": short_minutes,
        }

    def _runtime_minutes(
        self, temps: dict[Signal, dict[datetime, float]]
    ) -> dict[datetime, float] | None:
        """Hourly run time of heating in minutes from the daily query; None
        without a run time counter."""
        if (entity_id := self.entities.get(Signal.RUNTIME_HEATING)) is None:
            return None
        state = self.hass.states.get(entity_id)
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) if state else None
        minutes = {
            h: m
            for h, change in temps.get(Signal.RUNTIME_HEATING, {}).items()
            if (m := runtime_minutes(change, unit)) is not None
        }
        if not minutes and temps.get(Signal.RUNTIME_HEATING):
            self._count("unit:runtime_heating")
        return minutes

    @property
    def power_reason(self) -> str | None:
        """Why there is no measured power per outdoor class (power.py), or
        None when the signals allow it."""
        if self.template.previous_day:
            return NO_HOURLY_HEAT
        if (
            Signal.COMPRESSOR not in self.entities
            and Signal.RUNTIME_HEATING not in self.entities
        ):
            return NO_RUN_TIME
        if (
            heat_signal(self.entities, Mode.HEATING) is Signal.HEAT_TOTAL
            and not self.has_activity
        ):
            return NO_DHW_SPLIT  # hot water hours would count as heating
        if self.heat_coarse(Mode.HEATING):
            return COARSE_HEAT
        return None

    def _power(
        self,
        current: datetime,
        previous: datetime,
        yesterday: date,
        hours: dict[datetime, Totals],
        building: dict[datetime, Totals],
        outdoor: dict[datetime, float],
        temps: dict[Signal, dict[datetime, float]],
    ) -> None:
        """Measured heating power per outdoor class of both seasons
        (power.py), into the duty figures: the same days, the same season
        shown. Only data the analysis has read anyway."""
        if (reason := self.power_reason) is not None:
            self.duty["power"] = {"reason": reason}
            return
        minutes = self._runtime_minutes(temps)
        local = lambda at: at.astimezone(self.tz).date()  # noqa: E731
        spans = {
            "current": (local(current), yesterday),
            "previous": (local(previous), local(current) - timedelta(days=1)),
        }
        power: dict[str, Any] = {}
        for name, (first, last) in spans.items():
            found, days, from_statistics = full_hours(
                self.analysis_diary(), minutes, first, last, self.tz
            )
            duty = self.duty.get(name)
            power[name] = power_figures(
                hours,
                building,
                outdoor,
                found,
                first,
                last,
                self.tz,
                shares=shares(duty.classes, MIN_CLASS_HOURS)
                if isinstance(duty, DutyFigures)
                else {},
                lag=1 if self.template.day_values else 0,
                days=days,
                days_from_statistics=from_statistics,
            )
        self.duty["power"] = power
        figures = power.get(self.duty.get("season", ""))
        load = self.heat_load
        self.duty["expected_continuous_below_measured"] = (
            None
            if figures is None
            or load is None
            or not (load.sufficient or load.preliminary)
            else expected_continuous_below(
                load.heating_limit, load.slope_kw_per_k, figures.min_kw
            )
        )

    def seasons(self, now: datetime) -> tuple[datetime, datetime]:
        """Starts of the current and the previous heating season."""
        current = period_start(Period.SEASON, now, self.tz, self.marks.season_month)
        assert current is not None
        previous = period_start(
            Period.SEASON, current - timedelta(days=1), self.tz, self.marks.season_month
        )
        assert previous is not None
        if self.analysis_from is not None:
            # A fresh start: nothing before it, a previous season only when
            # the day lies before the current one.
            current = max(current, min(self.analysis_from, now))
            previous = min(max(previous, self.analysis_from), current)
        return current, previous

    def analysis_diary(self) -> list[dict[str, Any]]:
        """The diary for the analyses: without the days before the option
        "analysis from" (the counters and the projection keep all)."""
        if self.analysis_from is None:
            return self.diary
        first = self.analysis_from.astimezone(self.tz).date().isoformat()
        return [e for e in self.diary if str(e.get("day", "")) >= first]

    async def _async_refresh_analysis(self, now: datetime) -> None:
        """Performance curve of the current and the previous season (never
        mixed: a changed heating curve would blur both) and the heat load of
        the last complete season, or of the current one so far when the last
        gives nothing usable (heat_load.choose_season)."""
        self._analysing = True
        try:
            current, previous = self.seasons(now)
            hours, outdoor = await self.async_analysis_data(previous, now)
            # Heat load, signature and degree days describe the building:
            # with the boiler's heat in a hybrid system. Ratios, the
            # performance curve and the flow curve stay the heat pump's.
            building = await self.async_building_hours(hours, previous, now)

            def window(
                start: datetime, end: datetime, source: dict | None = None
            ) -> tuple[dict, dict]:
                return (
                    {h: t for h, t in (source or hours).items() if start <= h < end},
                    {h: v for h, v in outdoor.items() if start <= h < end},
                )

            this_season, last_season = window(current, now), window(previous, current)
            this_building = window(current, now, building)
            last_building = window(previous, current, building)
            self.curves = {
                "current": curve_as_dicts(
                    performance_curve(
                        *this_season, self.tz, min_electricity=self.min_electricity
                    )
                ),
                "previous": curve_as_dicts(
                    performance_curve(
                        *last_season, self.tz, min_electricity=self.min_electricity
                    )
                ),
            }
            self.curve_starts = {"current": current, "previous": previous}
            loads = {
                PREVIOUS_SEASON: heat_load(
                    *last_building, self.tz, design_temp=self.design_temp
                ),
                CURRENT_SEASON: heat_load(
                    *this_building, self.tz, design_temp=self.design_temp
                ),
            }
            season = choose_season(loads[PREVIOUS_SEASON], loads[CURRENT_SEASON])
            self.heat_load = loads[season]
            self.heat_load_season = season
            self.heat_load_window = (
                (current, now) if season == CURRENT_SEASON else (previous, current)
            )
            today = now.astimezone(self.tz).date()
            first = current.astimezone(self.tz).date()
            self.degree_days = degree_days(*this_building, self.tz, first, today)
            self.degree_days_previous = degree_days(
                *last_building, self.tz, previous.astimezone(self.tz).date(), first
            )
            # The previous season up to the same day: the whole previous
            # season holds the darker winter months, so heat per degree day
            # of a season so far compares fairly only with this window.
            self.degree_days_same_period = degree_days(
                *last_building,
                self.tz,
                previous.astimezone(self.tz).date(),
                max(previous.astimezone(self.tz).date(), year_before(today)),
            )
            data_from = min(hours) if hours else None
            if not self._data_from_known or data_from != self.data_from:
                self._dirty = True  # stored only when it changes
            self.data_from = data_from
            self._data_from_known = True
            self.analysed_at = now
            self.starts_baseline = await self._async_starts_baseline(current, now)
            self.starts_year_ago = await self._async_starts_year_ago(now)
            self.heating_days_year = self._heating_days_year(outdoor, now)
            if (entity_id := self.entities.get(Signal.STARTS_TOTAL)) is not None:
                seen = self._starts_seen
                kept = seen[1:] if seen and seen[0] == entity_id else None
                self.starts_baseline, kept = season_starts_baseline(
                    self.starts_baseline, kept, self.starts_total()[0], current, now
                )
                self._starts_seen = (entity_id, *kept) if kept else None
            # Flow and return in one query: the return (and the brine of a
            # brine/water heat pump) only adds a series for the look-back of
            # the Carnot efficiency factor.
            temps = await self._async_means(
                (Signal.FLOW_TEMP, Signal.RETURN_TEMP, Signal.SOURCE_TEMP),
                previous,
                now,
                changes=(Signal.RUNTIME_HEATING, Signal.STARTS_HEATING),
            )
            # The Carnot source: the brine when mapped, never mixed with the
            # outdoor temperature (carnot.py).
            carnot_hours = (
                temps.get(Signal.SOURCE_TEMP, {})
                if self.carnot_source == SOURCE_BRINE
                else outdoor
            )
            self.colder_dhw = self._colder_dhw(carnot_hours, now)
            flow = temps.get(Signal.FLOW_TEMP, {})
            if flow:
                self.flow_curves = {
                    name: flow_curve(
                        span[0],
                        {h: v for h, v in flow.items() if start <= h < end},
                        span[1],
                        self.tz,
                    )
                    for name, span, start, end in (
                        ("current", this_season, current, now),
                        ("previous", last_season, previous, current),
                    )
                }
            compared = await self._async_comparison_hours(previous, now, hours)
            self._health_findings(
                now, hours, outdoor, current, previous, compared, temps
            )
            today = now.astimezone(self.tz).date()
            self.spread_7d = spread_figure(self.analysis_diary(), today)
            self.efficiency_factors = self._efficiency_factors(
                now,
                current,
                previous,
                statistics_days(
                    hours,
                    flow,
                    temps.get(Signal.RETURN_TEMP, {}),
                    carnot_hours,
                    self.tz,
                ),
            )
            self.duty = self._duty(now, current, previous, temps, outdoor)
            try:
                self._power(
                    current,
                    previous,
                    today - timedelta(days=1),
                    hours,
                    building,
                    outdoor,
                    temps,
                )
            except Exception:  # never block the rest of the analysis
                _LOGGER.exception("Computing the measured power failed")
            self.oversize = oversizing(
                self.heat_load, self.rated_power, min_kw=self.min_power
            )
            self.findings["standby_rise"] = standby_rise(
                self.analysis_diary(), today, self.tz
            )
            self.findings["dhw_efficiency_drop"] = dhw_efficiency_drop(
                self.analysis_diary(), today, min_electricity=self.min_electricity
            )
            self.defrost_week = defrost_figures(
                self.defrosts, outdoor, now - timedelta(days=7), now
            )
            first = current.astimezone(self.tz).date()
            self.defrost_classes = compare_defrost_classes(
                defrost_classes(
                    self.analysis_diary(), first, today - timedelta(days=1)
                ),
                defrost_classes(
                    self.analysis_diary(),
                    previous.astimezone(self.tz).date(),
                    first - timedelta(days=1),
                ),
            )
            await self._async_check_outdoor(now)
            await self._async_check_pressure(now)
        except Exception:  # keep running; the sensors stay as they were
            _LOGGER.exception("Computing performance curve and heat load failed")
        finally:
            self._analysis_day = now.astimezone(self.tz).date()
            self._analysing = False
            self._notify()

    async def _async_comparison_hours(
        self, start: datetime, end: datetime, hours: dict[datetime, Totals]
    ) -> dict[datetime, Totals]:
        """Hourly energy for comparing periods in [start, end) with one method:
        the source counters alone when the periods span the switch to the own
        sensors (backfill.compare_on_source), else `hours` as booked."""
        if not compare_on_source(
            start, end, self._switch(), self.template.previous_day
        ):
            return hours
        source = by_hour(
            await self._async_source_hours(start, end),
            self.heat_modes,
            self.template.heat_includes_electricity,
            self.mode_shares,
            aux_heat=self.aux_heat,
        )
        return source or hours

    def _counter_check_due(self, now: datetime) -> bool:
        """Shortly after the start, then daily (as the analysis, but also
        without an outdoor temperature)."""
        if (
            wrong_kind(self.template) is None
            or "recorder" not in self.hass.config.components
        ):
            return False
        if self._counter_check_day is None:
            return now - self._started_at >= ANALYSIS_DELAY
        local = now.astimezone(self.tz)
        return local.date() != self._counter_check_day and local.hour >= ANALYSIS_HOUR

    async def _async_check_counters(self) -> None:
        """Repair issue for counters of the wrong kind (entries made before
        the check): a day counter booked as lifetime counter books nothing
        on days below 1 kWh, a lifetime counter booked as day values too
        much or nothing."""
        if (kind := wrong_kind(self.template)) is None:
            return
        found = await async_wrong_counters(
            self.hass,
            # The boiler's counters are lifetime counters of their own,
            # whatever the template's energy values are.
            [self.entities[s] for s in self._energy if s not in BOILER_KIND],
            kind,
            previous_day=self.template.previous_day,
        )
        self._set_issue(kind, found)

    def _health_findings(
        self,
        now: datetime,
        hours: dict[datetime, Totals],
        outdoor: dict[datetime, float],
        current: datetime,
        previous: datetime,
        compared: dict[datetime, Totals],
        temps: dict[Signal, dict[datetime, float]],
    ) -> None:
        """Efficiency drop and backup heater on mild days (health.py).

        `compared`: the hours the efficiency comparison uses, booked the same
        way on both sides (`_async_comparison_hours`); `temps`: hourly means
        of flow and return.
        """

        drop = self._efficiency_drop(now, outdoor, current, previous, compared, temps)
        if drop.problem is not None:
            self._efficiency_on = drop.problem
            self._dirty = True
        self.findings["efficiency_drop"] = drop

        if not any(
            s in self.entities for s in (*AUX_SIGNALS.values(), Signal.AUX_TOTAL)
        ):
            self.findings["aux_mild_weather"] = Finding(None, NO_AUX)
            return
        first, last = window_days(now.astimezone(self.tz).date())
        days = [
            d for d in daily_samples(hours, outdoor, self.tz) if first <= d.day <= last
        ]
        defrosts = [*self.defrosts]
        if self.tracker.open_defrost is not None:
            defrosts.append(self.tracker.open_defrost)
        self.findings["aux_mild_weather"] = aux_mild_weather(
            days,
            mild_from=self.aux_mild_from,
            threshold_kwh=AUX_KWH,
            defrost_aux=defrost_aux_by_day(defrosts, Mode.HEATING, self.tz),
        )

    async def _async_starts_year_ago(
        self, now: datetime
    ) -> tuple[int, datetime] | None:
        """Start counter 365 days ago from its statistics (the last hour
        before; one small query a day), for the starts of the last 12 months."""
        entity_id = self.entities.get(Signal.STARTS_TOTAL)
        if entity_id is None:
            return None
        at = self._local_day(now) - timedelta(days=365)
        found = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            at - timedelta(days=2),
            at,
            {entity_id},
            "hour",
            None,
            {"state"},
        )
        rows = [r for r in found.get(entity_id, []) if r.get("state") is not None]
        return (int(rows[-1]["state"]), at) if rows else None

    def _colder_dhw(
        self, sources: Mapping[datetime, float], now: datetime
    ) -> ColderDhw | None:
        """Saving of colder hot water over the normal charges of the last
        CHARGE_DAYS days (no disinfection, none with a gap), with the hourly
        mean of the Carnot source (outdoor, or the brine) at their start
        from the analysis' statistics."""
        if not self.has_charges or Signal.DHW_TEMP not in self.entities:
            return None
        samples = []
        for charge in self.charges:
            if (
                charge.end is None
                or charge.uncertain
                or charge.start_dhw_temp is None
                or charge.max_dhw_temp is None
                or is_disinfection(charge, self.disinfection_temp)
            ):
                continue
            hour = dt_util.as_utc(charge.start).replace(
                minute=0, second=0, microsecond=0
            )
            source = sources.get(hour)
            if source is None:
                continue
            samples.append(
                DhwCharge(
                    start=charge.start,
                    electricity_kwh=charge.electricity_kwh,
                    sink=(charge.start_dhw_temp + charge.max_dhw_temp) / 2,
                    source=source,
                )
            )
        return colder_dhw(
            samples,
            now - timedelta(days=CHARGE_DAYS),
            now,
            self.carnot_source,
        )

    def _heating_days_year(
        self, outdoor: Mapping[datetime, float], now: datetime
    ) -> tuple[int, float] | None:
        """Heating days of the last 12 months (outdoor mean below the
        heating limit of the heat load) and that limit."""
        load = self.heat_load
        if load is None or not (load.sufficient or load.preliminary):
            return None
        if (limit := load.heating_limit) is None:
            return None
        today = now.astimezone(self.tz).date()
        days = heating_days_per_year(
            outdoor, self.tz, today - timedelta(days=365), today, limit
        )
        return None if days is None else (days, limit)

    async def _async_starts_baseline(
        self, season: datetime, now: datetime
    ) -> tuple[int, datetime] | None:
        """Start counter at the start of the season from the statistics: the
        last hour before it, else the earliest hour after it."""
        entity_id = self.entities.get(Signal.STARTS_TOTAL)
        if entity_id is None:
            return None

        async def rows(start: datetime, end: datetime) -> list[dict[str, Any]]:
            found = await get_instance(self.hass).async_add_executor_job(
                statistics_during_period,
                self.hass,
                start,
                end,
                {entity_id},
                "hour",
                None,
                {"state"},
            )
            return [r for r in found.get(entity_id, []) if r.get("state") is not None]

        before = await rows(season - timedelta(days=2), season)
        if before:
            return int(before[-1]["state"]), season
        after = await rows(season, now)
        if not after:
            return None
        first = after[0]
        start = first["start"]
        if not isinstance(start, datetime):
            start = dt_util.utc_from_timestamp(start)
        return int(first["state"]), start

    async def _async_check_outdoor(self, now: datetime) -> None:
        """Repair issue when the outdoor temperature stands still or is
        implausible (from the hourly min/max statistics, so restarts do not
        hide a stuck sensor)."""
        entity_id = self.entities.get(Signal.OUTDOOR_TEMP)
        if entity_id is None:
            return
        today = self._local_day(now)
        yesterday = self._local_day(now, -1)
        start = min(yesterday, now - timedelta(hours=50))
        rows = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            start,
            now,
            {entity_id},
            "hour",
            {"temperature": UnitOfTemperature.CELSIUS},
            {"mean", "min", "max"},
        )
        stats: dict[datetime, tuple[float | None, float | None, float | None]] = {}
        for row in rows.get(entity_id, []):
            hour = row["start"]
            if not isinstance(hour, datetime):
                hour = dt_util.utc_from_timestamp(hour)
            stats[hour] = (row.get("mean"), row.get("min"), row.get("max"))
        hours_of_yesterday = [h for h in stats if yesterday <= h < today]
        found = outdoor_problem(stats, hours_of_yesterday)
        for kind in ("stuck", "implausible"):
            self._set_issue(
                f"outdoor_temp_{kind}",
                [entity_id] if found and found.kind == kind else [],
                hours=str(found.hours) if found else "",
            )

    async def _async_check_pressure(self, now: datetime) -> None:
        """Check "system pressure dropped" from the hourly mean pressures of
        the last 97 days (health.pressure_drop), once a day."""
        entity_id = self.entities.get(Signal.SYSTEM_PRESSURE)
        if entity_id is None:
            return
        rows = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            self._local_day(now, -97),
            now,
            {entity_id},
            "hour",
            {"pressure": UnitOfPressure.BAR},
            {"mean"},
        )
        hours: dict[datetime, float] = {}
        for row in rows.get(entity_id, []):
            if (value := row.get("mean")) is None:
                continue
            hour = row["start"]
            if not isinstance(hour, datetime):
                hour = dt_util.utc_from_timestamp(hour)
            hours[hour] = value
        self.findings["pressure_drop"] = pressure_drop(
            pressure_days(hours, self.tz),
            now.astimezone(self.tz).date(),
            min_bar=self.template.min_system_pressure,
        )

    def _energy_entities(self) -> dict[str, str]:
        """The meters the look-back was computed with; switching the
        backup heater's heat on or off computes it again as well."""
        meters = {s.value: self.entities[s] for s in self._energy}
        if self.aux_heat:
            meters[AUX_HEAT_KEY] = AUX_HEAT_KEY
        return meters

    async def _async_look_back_new_meters(self) -> None:
        """Energy meters added or changed since the look-back (Reconfigure, a
        template's preferred counter): the look-back again at once, as the
        button does. Where none is possible, the meters count as looked at."""
        stored = self._look_back_entities or {}
        changed = sorted(
            v for k, v in self._energy_entities().items() if stored.get(k) != v
        )
        try:
            await self.async_rebuild_history()
        except ServiceValidationError:  # no recorder, previous-day values
            self._look_back_entities = self._energy_entities()
            self._dirty = True
            return
        except HomeAssistantError:  # logged; the next start tries again
            return
        _LOGGER.info(
            "%s: look-back before the setup computed again for new meters %s",
            self.entry.title,
            changed,
        )

    async def async_rebuild_history(self) -> None:
        """Button: the energy before the setup anew from the statistics,
        with today's entities and rules (meters added under Reconfigure, a
        corrected rule after an update). What was booked since the setup
        stays; the imported statistics of the own sensors stay as well."""
        if "recorder" not in self.hass.config.components:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_recorder"
            )
        if self.since is None or self.template.previous_day:
            # Previous-day values: no usable statistics (see _async_backfill).
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_look_back"
            )
        until = (
            self.backfill_until if self.hourly and self.backfill_until else self.since
        )
        try:
            hourly = await self._async_source_hours(EARLIEST, until)
        except Exception as err:
            _LOGGER.exception("Reading the statistics for the look-back failed")
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="look_back_failed"
            ) from err
        self.marks.rebuild(
            self.since,
            lambda start: energy_between(
                hourly,
                start,
                until,
                self.heat_modes,
                self.template.heat_includes_electricity,
                self.mode_shares,
                aux_heat=self.aux_heat,
            ),
        )
        self._look_back_entities = self._energy_entities()
        self._dirty = True
        await self.async_save()
        self._notify()

    def _efficiency_drop(
        self,
        now: datetime,
        outdoor: dict[datetime, float],
        current: datetime,
        previous: datetime,
        compared: dict[datetime, Totals],
        temps: dict[Signal, dict[datetime, float]],
    ) -> Finding:
        """4.1a: the previous season's baseline model against the complete
        days of the current one. With a flow temperature in the statistics
        the lift is the model's x, else the outdoor day mean; both seasons
        take the sink alike (flow only when one lacks the return)."""
        local = lambda at: at.astimezone(self.tz).date()  # noqa: E731
        first, today = local(current), local(now)
        start = local(previous)

        def split(days: list[BaselineDay]) -> tuple[list[BaselineDay], ...]:
            return (
                [d for d in days if first <= d.day < today],
                [d for d in days if start <= d.day < first],
            )

        samples = daily_samples(compared, outdoor, self.tz)
        basis = BASIS_OUTDOOR
        cur, prev = split(outdoor_days(samples))
        flow = temps.get(Signal.FLOW_TEMP, {})
        if flow:
            ret = temps.get(Signal.RETURN_TEMP, {})

            def lifted(flow_only: bool) -> list[tuple[BaselineDay, float]]:
                found = statistics_days(
                    compared,
                    flow,
                    ret,
                    outdoor,
                    self.tz,
                    with_aux=True,
                    flow_only=flow_only,
                )
                return lift_days(found, samples)

            days = lifted(False)
            sides = [
                [(d, s) for d, s in days if first <= d.day < today],
                [(d, s) for d, s in days if start <= d.day < first],
            ]
            if any(flow_only_share(side) >= FLOW_ONLY_NOTE_SHARE for side in sides):
                days = lifted(True)
            lift_cur, lift_prev = split([d for d, _ in days])
            if len(lift_prev) >= MIN_PREVIOUS_DAYS or len(prev) < MIN_PREVIOUS_DAYS:
                basis, cur, prev = BASIS_LIFT, lift_cur, lift_prev
        return baseline_drop(
            cur,
            prev,
            basis=basis,
            threshold=self.drop_threshold,
            was_on=self._efficiency_on,
        )

    def _check_source_gap(self, now: datetime) -> None:
        """An open run is uncertain when an energy counter, the compressor or
        an activity signal went missing during it (temperatures do not count:
        they say nothing about the compressor)."""
        if (run := self.tracker.open_run) is None or run.uncertain:
            return
        core = {
            *(s for s in self.counters if s not in BOILER_KIND),
            Signal.COMPRESSOR,
            *self._activity_configured,
        }
        since = [
            at
            for entity_id, at in self._unavailable_since.items()
            if at >= run.start and self._signal_of.get(entity_id) in core
        ]
        if since and self.tracker.source_gap(min(since), now):
            self._count("run:source_gap")
            self._dirty = True

    def _check_stuck(self, now: datetime) -> None:
        """Running time per counter since it last rose; repair issues for
        stuck counters and long unavailable sources."""
        elapsed = (now - self._last_tick).total_seconds() if self._last_tick else 0.0
        self._last_tick = now
        mode = self.tracker.mode
        if self.tracker.compressor and elapsed > 0:
            if self.has_activity and mode is not None:
                keys = [
                    s.value
                    for s in (
                        heat_signal(self.entities, mode),
                        ELEC_SIGNALS[mode],
                        Signal.ELEC_TOTAL,
                    )
                    if s in self.counters
                ]
            else:
                keys = ["heat"] if self._heat_counters() else []
            for key in keys:
                self._stuck_seconds[key] = self._stuck_seconds.get(key, 0.0) + elapsed
        stuck = []
        for key, seconds in sorted(self._stuck_seconds.items()):
            signals = self._heat_counters() if key == "heat" else [Signal(key)]
            coarse = self.template.day_values or any(
                s not in self.decimal for s in signals
            )
            limit = (STUCK_COARSE if coarse else STUCK_DECIMAL).total_seconds()
            if (usual := self._usual_gap(key)) is not None:
                limit = max(
                    limit,
                    min(STUCK_LEARNED_FACTOR * usual, STUCK_COARSE.total_seconds()),
                )
            if self.template.previous_day:
                limit = STUCK_PREVIOUS_DAY.total_seconds()
            if seconds >= limit:
                stuck.extend(self.entities[s] for s in signals)
        longest = max(self._stuck_seconds.values(), default=0.0)
        self._set_issue("counter_stuck", stuck, hours=f"{longest / 3600:.1f}")
        unavailable = sorted(
            entity_id
            for entity_id, since in self._unavailable_since.items()
            if now - since >= UNAVAILABLE_LIMIT
        )
        self._set_issue(
            "source_unavailable",
            unavailable,
            minutes=str(int(UNAVAILABLE_LIMIT.total_seconds() // 60)),
        )

    def _usual_gap(self, key: str) -> float | None:
        """Usual running time between two rises of a counter (seconds)."""
        gaps = self._rise_gaps.get(key)
        if not gaps:
            return None
        if len(gaps) < 3:
            return min(gaps)
        return median(gaps)

    def _note_rise(self, key: str) -> None:
        """A counter rose: keep its running time since the last rise."""
        seconds = self._stuck_seconds.pop(key, None)
        if seconds:
            gaps = self._rise_gaps.setdefault(key, [])
            gaps.append(seconds)
            del gaps[:-RISE_GAPS_KEPT]

    def _heat_counters(self) -> list[Signal]:
        """The heat counters of the heat pump (per mode and the common one)."""
        return [
            s for s in (*HEAT_SIGNALS.values(), Signal.HEAT_TOTAL) if s in self.counters
        ]

    def _write_diary(self, now: datetime) -> None:
        """One entry for the day that just ended (health check, Stufe 3)."""
        day = (now.astimezone(self.tz) - timedelta(days=1)).date().isoformat()
        if self.diary and self.diary[-1].get("day") == day:
            return
        stats = self.cycles("yesterday", now)
        start, end = self.window("yesterday", now)
        seconds = activity_seconds(self.runs, self.tracker.open_run, start, end, now)
        energy = self.marks.energy(Period.YESTERDAY, self.totals)
        split = disinfection_split(
            self.charges,
            start,
            end,
            threshold=self.disinfection_temp,
            min_electricity=self.min_electricity,
        )
        self.diary.append(
            {
                "day": day,
                "outdoor": None
                if self.outdoor.value is None
                else round(self.outdoor.value, 1),
                "starts": stats.starts,
                "run_seconds": round(stats.runtime_seconds),
                "activity_seconds": {k: round(v) for k, v in seconds.items()},
                "short_runs": stats.short_runs,
                "defrosts": stats.defrosts,
                "defrost_seconds": round(stats.defrost_seconds),
                "spread": self.spread.as_dict(),
                "flow": self.flow.as_dict(),
                "flow_rate": self.flow_rate.as_dict(),
                "outdoor_heating": self.outdoor_heating.as_dict(),
                # Rooms of the heating curve check (rooms.py), only when set.
                **(
                    {"rooms": self.room_log.diary_entry()}
                    if self.room_map.rooms
                    else {}
                ),
                # The brine while heating (carnot.py), only when mapped.
                **(
                    {"source_heating": self.source_heating.as_dict()}
                    if Signal.SOURCE_TEMP in self.entities
                    else {}
                ),
                # Hours, heating seconds and heating starts per outdoor
                # class (duty.py); only with a compressor state.
                "classes": day_classes(
                    self.runs,
                    self.tracker.open_run,
                    {
                        h: m.value
                        for h, m in self.outdoor_hourly.items()
                        if start <= h < end and m.value is not None
                    },
                    min(now, end),
                    self.gaps,
                )
                if Signal.COMPRESSOR in self.entities
                else None,
                # Full heating hours as a bit mask over the day's hours
                # (power.py): one number a day; only with a compressor state.
                "full_hours": day_full_hours(
                    self.runs,
                    self.tracker.open_run,
                    day_hours(date.fromisoformat(day), self.tz),
                    min(now, end),
                    blocked=self._full_hour_blocks(),
                    gaps=self.gaps,
                )
                if Signal.COMPRESSOR in self.entities
                else None,
                # Late sources (hourly statistics, previous-day values)
                # have not booked the day yet at midnight.
                "energy": None
                if energy is None or self.hourly or self.template.previous_day
                else {k: round(v, 3) for k, v in energy.values.items() if v},
                # Normal hot water charges, for a comparison with last year.
                "charges": {
                    "count": split.normal.count,
                    "heat_kwh": round(split.normal.heat_kwh, 3),
                    "input_kwh": round(split.normal.input_kwh, 3),
                    "disinfections": split.disinfection.count,
                }
                if self.has_charges
                else None,
            }
        )
        del self.diary[:-DIARY_DAYS]

    def _full_hour_blocks(self) -> list[tuple[datetime, datetime | None]]:
        """Defrosts and hot water charges: no full heating hour touches one."""
        defrosts = [*self.defrosts, self.tracker.open_defrost]
        charges = [*self.charges, self.charge_tracker.open, self.charge_tracker.closing]
        return [(x.start, x.end) for x in (*defrosts, *charges) if x is not None]

    def _judge_rooms(self) -> None:
        """Heating curve check from the rooms in the diary (rooms.py)."""
        if not self.room_entities:
            return
        result = rooms_check(self.analysis_diary(), self.room_map.rooms)
        evidence = result.as_attributes(self.room_map.names)
        evidence["rooms_set"] = [
            self.room_map.names.get(a, a) for a in sorted(self.room_map.rooms)
        ]
        evidence["without_area"] = list(self.room_map.no_area)
        evidence["valves_without_room"] = list(self.room_map.no_room)
        self.findings["heating_curve_high"] = Finding(
            result.problem, result.reason, evidence
        )

    def _judge_spread(self) -> None:
        """At midnight: was yesterday's spread while heating negative?"""
        if self.spread.seconds < SWAPPED_MIN_SECONDS or self.spread.value is None:
            return  # too little heating: keep the last verdict
        value = round(self.spread.value, 1)
        self._swapped = value if value < SWAPPED_SPREAD_K else None
        self._dirty = True

    def _verdict_entities(self) -> dict[str, str | None]:
        return {
            "activity": self.entities.get(Signal.ACTIVITY),
            "flow": self.entities.get(Signal.FLOW_TEMP),
            "return": self.entities.get(Signal.RETURN_TEMP),
            "rate": self.entities.get(Signal.FLOW_RATE),
        }

    def _judge_flow(self) -> None:
        """At midnight: did yesterday's flow fit heat and spread?"""
        if Signal.FLOW_RATE not in self.entities:
            return
        energy = self.marks.energy(Period.YESTERDAY, self.totals)
        heat = 0.0 if energy is None else energy.get(Kind.HEAT, Mode.HEATING)
        found = flow_plausibility(heat, self.spread, self.flow_rate)
        if found.problem is None:
            return  # too little heating: keep the last verdict
        self._flow_verdict = found.evidence if found.problem else None
        self._dirty = True

    def _analysis_possible(self) -> bool:
        return (
            Signal.OUTDOOR_TEMP in self.entities
            and "recorder" in self.hass.config.components
        )

    @property
    def base_prices_pending(self) -> bool:
        """Whether the first hour with data (`data_from`, where the base
        prices start) is still to come from the first analysis after the
        setup: costs with base prices wait for it instead of counting them
        from the period start for a few minutes (waermewacht/integration#14).
        Once the analysis has run, even failed, they count as before."""
        return (
            not self._data_from_known
            and self._analysis_day is None
            and self._analysis_possible()
        )

    def _analysis_due(self, now: datetime) -> bool:
        if self._analysing or not self._analysis_possible():
            return False
        if self._analysis_day is None:
            return now - self._started_at >= ANALYSIS_DELAY
        local = now.astimezone(self.tz)
        return local.date() != self._analysis_day and local.hour >= ANALYSIS_HOUR

    async def async_hourly(
        self, entity_ids: set[str], start: datetime, end: datetime
    ) -> dict[str, dict[datetime, float]]:
        """Hourly change (kWh) of energy entities from the long-term statistics."""
        rows = await self._async_hourly_rows(entity_ids, start, end)
        return {
            entity_id: {hour: change for hour, change, _ in values}
            for entity_id, values in rows.items()
        }

    async def _async_hourly_rows(
        self, entity_ids: set[str], start: datetime, end: datetime
    ) -> dict[str, list[tuple[datetime, float, float | None]]]:
        """Hourly change and state (kWh) of energy entities, in order."""
        if not entity_ids or start >= end:
            return {}
        rows = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            start,
            end,
            entity_ids,
            "hour",
            {"energy": "kWh"},
            {"change", "state"},
        )
        hourly: dict[str, list[tuple[datetime, float, float | None]]] = {}
        for entity_id, entity_rows in rows.items():
            for row in entity_rows:
                if (change := row.get("change")) is None:
                    continue
                hour = row["start"]
                if not isinstance(hour, datetime):
                    hour = dt_util.utc_from_timestamp(hour)
                hourly.setdefault(entity_id, []).append(
                    (hour, change, row.get("state"))
                )
        return hourly

    def _source_statistic_ids(self) -> dict[Signal, str]:
        """Statistic id of each energy signal: the template's own (hourly
        statistics of the source), else the entity's."""
        registry = er.async_get(self.hass)
        ids = {}
        for signal in self._energy:
            entity_id = self.entities[signal]
            entry = registry.async_get(entity_id)
            own = (
                self.template.statistic_id(entry.unique_id)
                if entry is not None and entry.platform == self.template.platform
                else None
            )
            ids[signal] = own or entity_id
        return ids

    def _mapping_still_fits(self) -> bool:
        """Whether every configured energy entity is still the same signal
        for its template (Vaillant: the position of a series in the cloud's
        list may change, and with it what an entity measures)."""
        registry = er.async_get(self.hass)
        entries = [
            RegistryEntry(e.entity_id, e.platform, e.unique_id, e.original_name)
            for e in registry.entities.values()
            if e.platform == self.template.platform
        ]
        now_mapped = {
            entity_id: signal
            for match in find(self.template, entries)
            for signal, entity_id in match.entities.items()
        }
        for signal in self._energy:
            entity_id = self.entities[signal]
            entry = registry.async_get(entity_id)
            if entry is None or entry.platform != self.template.platform:
                continue  # chosen by hand: not the template's to judge
            if now_mapped.get(entity_id) not in (None, signal):
                _LOGGER.warning(
                    "%s no longer looks like %s; not booking until reconfigured",
                    entity_id,
                    signal,
                )
                return False
        return True

    async def _async_book_hours(self, now: datetime) -> None:
        """Book the hours the source wrote completely since the last time,
        each into the period it belongs to."""
        self._booking = True
        try:
            end = _hour(now)
            start = max(self.booked_until or end, end - HOURLY_CATCH_UP)
            if not self._mapping_still_fits():
                # The cloud reordered its series since the start: stop.
                self._mapping_ok = False
                return
            plausible = await self._async_source_hours(
                start - HOURLY_LOOKBACK, end, common=False
            )
            hours, next_start = bookable_hours(plausible, start, end)
            booked = by_hour(
                plausible,
                self.heat_modes,
                self.template.heat_includes_electricity,
                self.mode_shares,
                aux_heat=self.aux_heat,
            )
            for hour in hours:
                self.totals = self.totals + booked[hour]
                self.marks.book_late(hour, booked[hour])
            if next_start != start or self.booked_until is None:
                self.booked_until = next_start
                self._prune_shares()
                self._dirty = True
                self._notify()
        except Exception:  # keep running; the next tick tries again
            _LOGGER.exception("Booking the hourly statistics failed")
        finally:
            self._booking = False

    async def _async_source_hours(
        self,
        start: datetime,
        end: datetime,
        signals: Collection[Signal] | None = None,
        *,
        common: bool = True,
    ) -> HourlyChanges:
        """Hourly changes of the source counters, by signal.

        A counter may also exist under an older id with longer statistics
        (EMS-ESP after a change of its id format): its hours fill in where
        the configured entity has none. All counters (`signals` None) start
        where heat and electricity both have statistics
        (backfill.common_hours); `common` False for the hourly booking of a
        cloud source, which waits for missing rows itself (bookable_hours).
        """
        history: dict[str, list[str]] = self.entry.data.get(CONF_HISTORY, {})
        ids = {
            s: [self._statistic_ids[s], *history.get(self.entities[s], [])]
            for s in self._energy
            if signals is None or s in signals
        }
        rows = await self._async_hourly_rows(
            {i for group in ids.values() for i in group}, start, end
        )
        result: HourlyChanges = {}
        missing: dict[Signal, set[datetime]] = {}
        for signal, (primary, *older) in ids.items():
            # A sum started anew (meter replaced; mypyllant after a week
            # without a fetch), more than a heat pump can do in an hour (a
            # unit glitch of the source) or the fall back after such a jump.
            merged: dict[datetime, float] = {}
            rejected: set[datetime] = set()
            for entity_id in (*older, primary):
                kept, left_out = plausible_hours(
                    rows.get(entity_id, []),
                    MAX_POWER_KW * HOURLY_MARGIN,
                    STATISTICS_DIP_KWH,
                )
                merged.update(kept)
                for hour in left_out:
                    if entity_id == primary:
                        merged.pop(hour, None)  # not filled in from an older id
                rejected.update(left_out)
            if rejected:
                self._note_rejected(signal, rejected)
                # An older id may fill in an hour the primary has no row for.
                missing[signal] = {h for h in rejected if h not in merged}
            if merged:
                result[signal] = merged
        # Heat and electricity of one balance group lose such an hour together
        # (a heat hour left out made its electricity standby).
        result = dict(drop_together(result, missing, ids))
        if signals is None and common:
            return common_hours(result, ids)
        return result

    # Report for any period.

    @property
    def elec_modes(self) -> list[Mode]:
        """Modes with electricity (own counter or the common one)."""
        return [m for m in Mode if has_elec(self.entities, m)]

    @property
    def modes(self) -> list[Mode]:
        """Modes with a heat counter and electricity."""
        return [m for m in self.elec_modes if has_heat(self.entities, m)]

    @property
    def aux_used(self) -> bool:
        """Whether the backup heater counted anything since setup (backfill
        included). A hybrid whose boiler defrosts often has a heater counter
        that never moves; the card leaves the heater checks out then."""
        return any(self.totals.get(Kind.AUX, mode) > 0 for mode in Mode)

    async def async_report(self, start: datetime, end: datetime) -> dict[str, Any]:
        """Figures for [start, end) from the long-term statistics.

        Before the first full hour after setup: source counters (standby
        estimated per hour); from then on: Wärmewacht's own energy sensors.
        """
        hours = await self._async_hours(start, end)
        switch = self._switch()
        total = Totals()
        for totals in hours.values():
            total = total + totals
        months = [
            {
                "month": month,
                **figures(
                    totals,
                    self.min_electricity,
                    self.modes,
                    self.elec_modes,
                    heat_missing_modes(self.entities),
                ),
            }
            for month, totals in by_month(hours, self.tz).items()
        ]
        degrees: dict[str, Any] = {}
        if Signal.OUTDOOR_TEMP in self.entities and Mode.HEATING in self.modes:
            # Whole local days only; a partial first or last day is missing.
            first = start.astimezone(self.tz).date()
            last = (end - timedelta(microseconds=1)).astimezone(self.tz).date()
            days, _, _ = daily_degree_days(
                await self.async_building_hours(hours, start, end),
                await self.async_outdoor_hours(start, end),
                self.tz,
                first,
                last + timedelta(days=1),
            )
            degrees = {"degree_days": degree_day_figures(days)}
            if self.has_boiler:
                # Heat per degree day counts the boiler's heat too; the heat
                # of the months above is the heat pump's alone.
                degrees["degree_days"]["includes_boiler_heat"] = True
            per_month = degree_days_by_month(days)
            for row in months:
                row["degree_days"] = per_month.get(row["month"])
        return {
            "data_until": dt_util.as_local(max(hours) + timedelta(hours=1)).isoformat()
            if hours
            else None,
            "estimated_until": dt_util.as_local(min(switch, end)).isoformat()
            if start < switch
            else None,
            **figures(
                total,
                self.min_electricity,
                self.modes,
                self.elec_modes,
                heat_missing_modes(self.entities),
            ),
            **degrees,
            "months": months,
        }

    def _switch(self) -> datetime:
        """First full hour of Wärmewacht's own energy sensors (never for
        sources with hourly statistics: theirs are exact, ours late)."""
        if self.hourly:
            return datetime.max.replace(tzinfo=dt_util.UTC)
        since = self.since or EARLIEST
        return since.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)

    async def _async_hours(
        self, start: datetime, end: datetime
    ) -> dict[datetime, Totals]:
        """Energy per hour in [start, end): source counters before the switch
        (standby estimated per hour), own energy sensors after it."""
        switch = self._switch()
        hours: dict[datetime, Totals] = {}
        if self.template.previous_day:
            # The own sensors book a day's total just after the next
            # midnight: a day later, back onto its day.
            own = await self._async_own_hours(max(start, switch) + DAY, end + DAY)
            return {hour - DAY: totals for hour, totals in own.items()}
        if start < switch:
            source = await self._async_source_hours(start, min(end, switch))
            hours.update(
                by_hour(
                    source,
                    self.heat_modes,
                    self.template.heat_includes_electricity,
                    self.mode_shares,
                    aux_heat=self.aux_heat,
                )
            )
        if end > switch:
            own = await self._async_own_hours(max(start, switch), end)
            for hour, totals in own.items():
                hours[hour] = hours.get(hour, Totals()) + totals
        return hours

    async def _async_rebase(self, period: Period, now: datetime) -> None:
        """Recompute a period from the statistics instead of starting it anew
        now (season start month changed, or a period new in this version)."""
        start = period_start(period, now, self.tz, self.marks.season_month)
        energy = Totals()
        # Hourly statistics: hours from booked_until on are booked by the tick.
        end = self.booked_until if self.hourly and self.booked_until else now
        if start is not None and "recorder" in self.hass.config.components:
            try:
                for totals in (await self._async_hours(start, end)).values():
                    energy = energy + totals
            except Exception:  # keep running; the period then starts now
                _LOGGER.exception(
                    "Recomputing the %s from the statistics failed", period
                )
        self.marks.marks[period] = self.totals - energy
        self.marks.starts[period] = start
        self._dirty = True

    async def _async_own_hours(
        self, start: datetime, end: datetime
    ) -> dict[datetime, Totals]:
        registry = er.async_get(self.hass)
        keys = {
            entity_id: key
            for key in OWN_KEYS
            if (
                entity_id := registry.async_get_entity_id(
                    "sensor", DOMAIN, f"{self.entry.entry_id}_{key}"
                )
            )
        }
        rows = await self.async_hourly(set(keys), start, end)
        changes: dict[datetime, dict[str, float]] = {}
        for entity_id, values in rows.items():
            for hour, change in values.items():
                changes.setdefault(hour, {})[keys[entity_id]] = change
        return {hour: own_hour(values) for hour, values in changes.items()}

    # State changes.

    @callback
    def _on_state_change(self, event: Event[EventStateChangedData]) -> None:
        if (state := event.data["new_state"]) is None:
            return
        self._handle(state.entity_id, state, state.last_updated)

    @property
    def has_activity(self) -> bool:
        """Whether an activity is known (entity or flags)."""
        return bool(self._activity_configured)

    @property
    def standby_separable(self) -> bool:
        """Whether standby can be told apart for a metered mode: from its
        heat, or from the compressor with live counters."""
        return any(
            has_elec(self.entities, m)
            and (
                m in self.heat_modes
                or (not self.template.day_values and Signal.COMPRESSOR in self.entities)
            )
            for m in Mode
        )

    @property
    def has_charges(self) -> bool:
        """Hot water charges need the activity and live hot water counters
        (day values arrive too late to belong to a charge)."""
        return (
            self.has_activity
            and not self.template.day_values
            and not self.hourly
            and has_heat(self.entities, Mode.DHW)
            and has_elec(self.entities, Mode.DHW)
        )

    def charge_split(self, now: datetime) -> DisinfectionSplit:
        """Normal and disinfection charges of the last CHARGE_DAYS days."""
        return disinfection_split(
            self.charges,
            now - timedelta(days=CHARGE_DAYS),
            now + timedelta(seconds=1),
            threshold=self.disinfection_temp,
            min_electricity=self.min_electricity,
        )

    def _finish_charge(self, charge: Charge | None) -> None:
        if charge is None:
            return
        self.charges.append(charge)
        self._update_charge_finding(charge.end or dt_util.utcnow())
        self._dirty = self._history_dirty = True
        self._notify()

    def _update_charge_finding(self, now: datetime) -> None:
        self.findings["aux_dhw_charges"] = aux_dhw_charges(self.charge_split(now))

    def _note_hot(self, at: datetime) -> None:
        """A thermal disinfection starts when the storage reaches the
        threshold; it may start again after cooling down by the release."""
        if (value := self._dhw_temp) is None:
            return
        if value >= self.disinfection_temp and not self._hot:
            self._hot = True
            self.last_disinfection = at
            self._dirty = True
        elif value < self.disinfection_temp - DISINFECTION_RELEASE_K and self._hot:
            self._hot = False
            self._dirty = True

    def _activity_of(
        self, states: dict[Signal, str | None], compressor: bool | None
    ) -> Activity | None:
        """Activity from raw states of the activity entity and its parts;
        while the activity entity is unknown or unavailable, from the local
        stand-in (ACTIVITY_LOCAL) if there is one."""
        base = (
            self.template.parse_activity(states.get(Signal.ACTIVITY))
            if Signal.ACTIVITY in self._activity_configured
            else None
        )
        if base is None and self._activity_missing(states):
            base = self._local_activity()
        return combine(base, states, self._activity_configured, compressor)

    def _activity_missing(self, states: Mapping[Signal, str | None]) -> bool:
        """The activity entity has no value now (not a foreign one)."""
        return Signal.ACTIVITY in self._activity_configured and states.get(
            Signal.ACTIVITY
        ) in (None, "unknown", "unavailable", "")

    def _local_activity(self) -> Activity | None:
        """The local stand-in's activity, None without one or if not safe."""
        entity_id = self.entities.get(Signal.ACTIVITY_LOCAL)
        if entity_id is None:
            return None
        state = self.hass.states.get(entity_id)
        found = local_activity(
            state.state if state is not None else None, self._local_speaks_dhw
        )
        if found is not None:
            self._count("activity:local")
        return found

    @property
    def _activity_needs_compressor(self) -> bool:
        """Flags only: a run without a flag is heating (activity.combine)."""
        return Signal.ACTIVITY not in self._activity_configured and bool(
            self._activity_configured
        )

    def _apply_activity(
        self, at: datetime, changed: tuple[Signal, str] | None = None
    ) -> None:
        """Work out the activity from the current states and hand it on."""
        current = {
            s: st.state
            for s in self._activity_configured
            if (st := self.hass.states.get(self.entities[s])) is not None
        }
        if changed is not None:
            current[changed[0]] = changed[1]
        activity = self._activity_of(current, self.tracker.compressor)
        if changed is None and activity == self.tracker.activity:
            return
        if (
            activity is Activity.DEFROST
            and self.tracker.activity is not Activity.DEFROST
        ):
            self._note_defrost_start(at)
        if (defrost := self.tracker.set_activity(activity, at)) is not None:
            self.defrosts.append(defrost)
            self._dirty = self._history_dirty = True
            self._notify()
        if self.has_charges:
            self._finish_charge(
                self.charge_tracker.set_activity(activity, at, self._dhw_temp)
            )
            self._dirty = True

    def _handle(self, entity_id: str, state: State, at: datetime) -> None:
        signal = self._signal_of.get(entity_id)
        if signal is None:
            return
        if state.state == "unavailable" and signal not in NO_VALUE_UNAVAILABLE:
            self._unavailable_since.setdefault(entity_id, at)
        else:
            self._unavailable_since.pop(entity_id, None)
        self._note_mode(at)
        self._sample(at)
        if signal in self.counters:
            self._handle_counter(signal, state, at)
        elif signal in self._shared:
            self._observe_share(signal, state, at)
        elif signal is Signal.COMPRESSOR:
            on = parse_compressor(state.state)
            self._compressor_text = (
                state.state
                if on is None and state.state not in ("unavailable", "unknown")
                else None
            )
            had_open = self.tracker.open_run is not None
            # Status texts while it runs through are no finding (4.13).
            self.status.compressor_state(on)
            run = self.tracker.set_compressor(on, at)
            if gaps := self.tracker.take_gaps():
                self.gaps.extend(gaps)
                self._history_dirty = True
            if not had_open and self.tracker.open_run and self.tracker.open_run.counted:
                self.own_starts += 1
            if run is not None:
                self.runs.append(run)
                self._history_dirty = True
                self.spawn(self.async_save(), "save", cancel=False)
                self._notify()
            if self._activity_needs_compressor:
                self._apply_activity(at)
        elif signal is Signal.ACTIVITY_LOCAL:
            if state.state.strip().casefold() == "dhw" and not self._local_speaks_dhw:
                self._local_speaks_dhw = self._dirty = True
            current = {
                s: st.state
                for s in self._activity_configured
                if (st := self.hass.states.get(self.entities[s])) is not None
            }
            if self._activity_missing(current):
                self._apply_activity(at)
        elif signal in self._activity_configured:
            if signal is Signal.ACTIVITY and self.template.is_foreign_activity(
                state.state
            ):
                if not self._activity_foreign:
                    self._activity_foreign = self._dirty = True
                self._count("activity:foreign")
            elif signal is Signal.ACTIVITY:
                other = self.template.parse_activity(state.state) is Activity.OTHER
                if other:
                    self._count(f"activity:{state.state}")
                self._note_status(state.state, at, other)
            self._apply_activity(at, (signal, state.state))
        elif signal is Signal.FLOW_TEMP:
            self._flow_temp = _float(state)
        elif signal is Signal.RETURN_TEMP:
            self._return_temp = _float(state)
        elif signal is Signal.FLOW_RATE:
            value = _float(state)
            try:
                self._flow_rate_lph = flow_lph(
                    value, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
                )
            except KeyError:
                self._flow_rate_lph = None
                self._count("unit:flow_rate")
        elif signal is Signal.DHW_TEMP:
            self._dhw_temp = _float(state)
            self.charge_tracker.temperature(self._dhw_temp)
            self._note_hot(at)
        self._sampling = self._sample_condition()

    def _note_status(self, state: str, at: datetime, other: bool) -> None:
        """A text of the activity entity: count the entry of a text without
        a mode (health check 4.13), saved with the live file."""
        if self.status.observe(state, at, at.astimezone(self.tz).date(), other):
            self._dirty = True
            self._update_status_finding(at)

    def _note_defrost_start(self, at: datetime) -> None:
        """A protection text shortly before a defrost belongs to it (4.13)."""
        counted, dropped = self.status.defrost(at)
        for _ in range(dropped):
            self._count("status:before_defrost")
        if counted:
            self._dirty = True
            self._update_status_finding(at)

    def _settle_status(self, now: datetime) -> None:
        """Count protection texts that no defrost followed (4.13)."""
        if self.status.settle(now):
            self._dirty = True
            self._update_status_finding(now)

    def _update_status_finding(self, now: datetime) -> None:
        today = now.astimezone(self.tz).date()
        if self.status.prune(today):
            self._dirty = True
        self.findings["status_messages"] = self.status.finding(today)

    def _handle_counter(self, signal: Signal, state: State, at: datetime) -> None:
        if (value := _float(state)) is None:
            return
        try:
            kwh = to_kwh(value, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT))
        except KeyError:
            self._count(f"unit:{signal}")
            return
        if kwh != round(kwh):
            self.decimal.add(signal)
        counter = self.counters[signal]
        previous, before = counter.last_time, counter.last_value
        # Not stuck when the value read rises, even below a held baseline.
        seen = before if counter.last_reading is None else counter.last_reading
        rose = seen is not None and kwh > seen
        update = counter.update(kwh, at)
        if update.event is CounterEvent.JUMP:
            self._note_jump(signal, before, kwh, previous, at)
        if rose:
            self._note_rise(signal.value)
            if signal in HEAT_SIGNALS.values() or signal is Signal.HEAT_TOTAL:
                self._note_rise("heat")
        elif update.event is CounterEvent.RESET:
            self._stuck_seconds.pop(signal.value, None)
            if signal in HEAT_SIGNALS.values() or signal is Signal.HEAT_TOTAL:
                self._stuck_seconds.pop("heat", None)
        if update.event not in (None, CounterEvent.FIRST):
            self._count(f"{update.event}:{signal}")
        if update.delta <= 0:
            return
        self._book(signal, update.delta, previous, at)
        self._dirty = True

    def _observe_share(self, signal: Signal, state: State, at: datetime) -> None:
        """A common meter of an hourly source moved: note how much it rose
        in the mode running (as the live booking would book it). The hourly
        booking splits the hour's change of the statistics by that."""
        if (value := _float(state)) is None:
            return
        try:
            kwh = to_kwh(value, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT))
        except KeyError:
            return
        last = self._shared_last.get(signal)
        self._shared_last[signal] = kwh
        if last is None or kwh <= last or kwh - last > MAX_POWER_KW:
            return  # first value, reset, or a jump (the booking drops it)
        hour = _hour(at)
        if self._shares_from is None or hour < self._shares_from:
            return
        mode = self.tracker.mode or Mode.HEATING
        by_mode = self.mode_shares.setdefault(hour, {}).setdefault(signal, {})
        by_mode[mode] = by_mode.get(mode, 0.0) + kwh - last
        if mode is not Mode.HEATING:
            # Kept beyond the booking (_prune_shares): save it.
            self._history_dirty = True

    def _prune_shares(self) -> None:
        """Drop the shares of booked hours that split nothing (heating only
        books the same without) and all older than SHARES_DAYS."""
        if not self.mode_shares or self.booked_until is None:
            return
        oldest = self.booked_until - timedelta(days=SHARES_DAYS)
        for hour in list(self.mode_shares):
            heating_only = all(
                set(by_mode) <= {Mode.HEATING}
                for by_mode in self.mode_shares[hour].values()
            )
            if hour < oldest or (hour < self.booked_until and heating_only):
                del self.mode_shares[hour]

    def _note_jump(
        self,
        signal: Signal,
        before: float | None,
        kwh: float,
        previous: datetime | None,
        at: datetime,
    ) -> None:
        self.jumps.append(
            {
                "signal": signal.value,
                "at": at.isoformat(),
                "from": before,
                "to": kwh,
                "seconds": None
                if previous is None
                else round((at - previous).total_seconds(), 1),
            }
        )
        del self.jumps[:-JUMPS_KEPT]
        self._dirty = True

    def _book(
        self, signal: Signal, kwh: float, previous: datetime | None, at: datetime
    ) -> None:
        if signal is Signal.AUX_TOTAL:
            mode = self.tracker.mode or Mode.HEATING
            kind = Kind.AUX
        elif signal is Signal.ELEC_TOTAL:
            # One meter for all modes: the mode running, else heating.
            mode = self.tracker.mode
            if mode is None or not has_elec(self.entities, mode):
                mode = Mode.HEATING
            kind = Kind.ELEC if self._running(mode, previous, at) else Kind.STANDBY
        elif signal is Signal.HEAT_TOTAL:
            # One heat meter for heating and hot water: the mode running or
            # (defrost, pump overrun, standby) the mode that ran last, else
            # heating. While cooling it books nothing: a heat meter counts
            # no heat then, cooling has a meter of its own if any.
            mode = self.tracker.mode or Mode.HEATING
            if mode not in total_heat_modes(self.entities):
                self._count(f"heat_total_not_booked:{mode}")
                return
            kind = Kind.HEAT
            self._heat_at[mode] = at
        elif signal is Signal.ELEC_DEFROST:
            # A defrost serves the mode that ran (Lambda, iDM count it apart).
            mode = self.tracker.mode or Mode.HEATING
            kind = Kind.ELEC
        elif signal is Signal.ELEC_STANDBY:
            mode, kind = Mode.HEATING, Kind.STANDBY
        elif signal in BOILER_KIND:
            # Boiler of a hybrid system: not a heat pump figure, no charge.
            self._add(BOILER_KIND[signal], MODE_OF[signal], kwh, at)
            return
        else:
            mode = MODE_OF[signal]
            if signal in HEAT_SIGNALS.values():
                kind = Kind.HEAT
                self._heat_at[mode] = at
            elif signal in ELEC_SIGNALS.values():
                if self.template.day_values:
                    self._pending.append((mode, kwh, at))
                    return
                kind = Kind.ELEC if self._running(mode, previous, at) else Kind.STANDBY
            else:
                kind = Kind.AUX
        defrost = self._defrost_of(signal, kind, at)
        if defrost is not None:
            defrost.add_aux(mode, kwh)
            if defrost.end is not None:  # already in the history file
                self._history_dirty = True
        self._add(kind, mode, kwh, at)
        aux_heat = kind is Kind.AUX and self.aux_heat
        if aux_heat:
            # Not in _heat_at: the heater's heat says nothing about the
            # compressor running.
            self._add(Kind.HEAT, mode, kwh, at)
        if mode is Mode.DHW:
            self._set_charge_late()
            self.charge_tracker.add(kind, kwh, at, defrost=defrost is not None)
            if aux_heat:
                self.charge_tracker.add(Kind.HEAT, kwh, at)

    def _defrost_of(self, signal: Signal, kind: Kind, at: datetime) -> Defrost | None:
        """The defrost that backup heater energy belongs to (runs.DEFROST_LATE).

        Only with a live counter in 0.01 kWh: whole kWh, day values and
        hourly statistics come too late or too coarse to tell a defrost of
        a few minutes; their energy stays with the mode as before.
        """
        if kind is not Kind.AUX or signal not in self.decimal:
            return None
        if self.hourly or self.template.day_values or self.template.previous_day:
            return None
        return self.tracker.defrost_at(at)

    def _set_charge_late(self) -> None:
        """How long a charge takes late energy: longer for whole kWh and for
        hot water counters that rise only rarely while running, as learned
        for stuck counters (charges.late_window)."""
        signals = (heat_signal(self.entities, Mode.DHW), ELEC_SIGNALS[Mode.DHW])
        self.charge_tracker.late = late_window(
            self.resolution(Mode.DHW) >= 1,
            (self._rise_gaps.get(s.value, []) for s in (*signals, Signal.ELEC_TOTAL)),
        )

    def _add(self, kind: Kind, mode: Mode, kwh: float, at: datetime) -> None:
        """Book energy that arrived at `at`; a previous-day value goes into
        the previous day (and its month and season)."""
        self.totals.add(kind, mode, kwh)
        if self.template.previous_day and kind not in (Kind.BOILER, Kind.FUEL):
            day = at.astimezone(self.tz).date() - timedelta(days=1)
            noon = datetime.combine(day, time(12), tzinfo=self.tz)
            booked = Totals()
            booked.add(kind, mode, kwh)
            self.marks.book_late(noon, booked)

    def _resolve_pending(self, now: datetime, final: bool = False) -> None:
        """Book waiting electricity of day values: standby when the same
        fetch brought no heat of its mode (the compressor state cannot tell,
        the values are up to two hours late)."""
        waiting = []
        for mode, kwh, at in self._pending:
            if not final and now - at < PENDING_DELAY:
                waiting.append((mode, kwh, at))
                continue
            if mode not in self.heat_modes:
                # No heat to tell standby from: running electricity.
                self._add(Kind.ELEC, mode, kwh, at)
                self._dirty = True
                continue
            heat_at = self._heat_at.get(mode)
            running = heat_at is not None and heat_at >= at - SAME_FETCH
            if self.template.previous_day and not running:
                # The same day total twice brings no state change: the heat
                # counter itself says whether the day had heat.
                counter = self.counters.get(HEAT_SIGNALS[mode])
                running = bool(counter and (counter.last_value or 0) > 0)
            self._add(Kind.ELEC if running else Kind.STANDBY, mode, kwh, at)
            self._dirty = True
        self._pending = waiting

    def _running(self, mode: Mode, previous: datetime | None, at: datetime) -> bool:
        """Whether electricity of `mode` from `previous` to `at` came from a run.

        Standby: the mode delivered no heat and (with a compressor state) the
        compressor did not run in that mode.

        Without a compressor state and with a heat meter in whole kWh, the
        heat steps only every hour or two while the electricity reports every
        few minutes: electricity counts as running within COARSE_WINDOW hours
        after the last heat step of its mode, the same window as the look-back
        (backfill.near_heat_hours), so live and look-back agree. With decimals
        the window is DECIMAL_WINDOW: a meter in 0.1 kWh steps still steps
        only every few minutes. No rebooking: a run after a longer pause
        counts as standby until its first heat step, standby right after a
        run as running.
        """
        if self._heat_moved(mode, previous):
            return True
        if Signal.COMPRESSOR not in self.entities:
            if not has_heat(self.entities, mode):
                return True
            # Per mode: a step of the common heat meter (HEAT_TOTAL) marks
            # only the mode it was booked to.
            heat_at = self._heat_at.get(mode)
            if heat_at is None:
                return False
            window = (
                timedelta(hours=COARSE_WINDOW)
                if self.heat_coarse(mode)
                else DECIMAL_WINDOW
            )
            return at - heat_at <= window
        if not self.tracker.was_running_since(previous):
            return False
        if Signal.ACTIVITY not in self.entities:
            return True
        seen = self._mode_seen.get(mode)
        return seen is not None and (previous is None or seen > previous)

    def _heat_moved(self, mode: Mode, previous: datetime | None) -> bool:
        if (at := self._heat_at.get(mode)) and previous and at > previous:
            return True
        # The heat counter may report its increase a moment later; the
        # common one only for the mode it books to now.
        signal = heat_signal(self.entities, mode)
        if signal is Signal.HEAT_TOTAL and (self.tracker.mode or Mode.HEATING) != mode:
            return False
        counter = self.counters.get(signal)
        state = self.hass.states.get(self.entities.get(signal, ""))
        if counter is None or counter.last_value is None or state is None:
            return False
        if (value := _float(state)) is None:
            return False
        try:
            kwh = to_kwh(value, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT))
        except KeyError:
            return False
        return kwh > counter.last_value + 1e-6

    def _note_mode(self, at: datetime) -> None:
        """Remember until when each mode was active with the compressor on.

        Never back in time: at the start a counter comes with the time of its
        last change, which can be days old."""
        if self.tracker.compressor and (mode := self.tracker.mode) is not None:
            seen = self._mode_seen.get(mode)
            self._mode_seen[mode] = at if seen is None else max(seen, at)

    def _sample_condition(self) -> bool:
        """Compressor heating; without an activity hot water runs would mix in."""
        if Signal.COMPRESSOR in self.entities and not self.tracker.compressor:
            return False
        return self.tracker.activity is Activity.HEATING

    def _sample(self, at: datetime) -> None:
        """Add the time since the last sample to today's means.

        The sample clock only moves forward. At the start a counter comes with
        the time of its last change (days old after a reload); going back to it
        counted the whole time since then a second time as heating, and the
        spread had 188 hours on one day (simon42 95035 #393, 03.12.2026)."""
        if self._sample_at is not None and at <= self._sample_at:
            return
        if self._sample_at is not None and self._sampling:
            seconds = (at - self._sample_at).total_seconds()
            if self._flow_temp is not None:
                self.flow.add(self._flow_temp, seconds)
                if self._return_temp is not None:
                    self.spread.add(self._flow_temp - self._return_temp, seconds)
            if self._flow_rate_lph is not None:
                self.flow_rate.add(self._flow_rate_lph, seconds)
            self._zero_flow.add(self._flow_rate_lph, seconds)
        self._sample_at = at

    def _count(self, key: str) -> None:
        self.events[key] = self.events.get(key, 0) + 1

    def _note_rejected(self, signal: Signal, hours: Collection[datetime]) -> None:
        """Keep the latest REJECTED_KEPT hours left out for `signal` and count
        each hour once: every read of the statistics (cards, analysis, hourly
        booking) finds the same hours again."""
        seen = self.rejected_seen.setdefault(signal.value, set())
        seen.update(hours)
        self.events[f"hour_rejected:{signal.value}"] = len(seen)
        found = {*self.rejected_hours.get(signal.value, []), *hours}
        self.rejected_hours[signal.value] = sorted(found)[-REJECTED_KEPT:]

    # Minute tick: period boundaries, sensor updates, throttled saving.

    async def _async_refresh_prices(self, now: datetime) -> None:
        """Hourly prices of the price sensor and the season priced with them."""
        assert self.prices is not None
        season = self.marks.starts.get(Period.SEASON) or period_start(
            Period.SEASON, now, self.tz, self.marks.season_month
        )
        assert season is not None
        # Sources with hourly statistics: only the hours booked so far.
        end = self.booked_until if self.hourly and self.booked_until else now
        try:
            await self.prices.async_refresh(min(end, now), season, self._async_hours)
        except Exception:  # keep running; the costs wait for the next hour
            _LOGGER.exception(
                "Reading the prices and meters for the costs failed (%s, %s)",
                self.price_entity,
                self.grid_entity,
            )
        finally:
            self._notify()

    @callback
    def _on_tick(self, now: datetime) -> None:
        self._note_mode(now)
        self._sample(now)
        self.tracker.tick(now)
        self._check_source_gap(now)
        self._set_charge_late()
        self._finish_charge(self.charge_tracker.tick(now))
        self._settle_status(now)
        # Before a period boundary, book all waiting electricity in the period
        # its heat went to.
        self._resolve_pending(now, final=self.marks.due(now))
        if now - self._started_at >= ISSUE_GRACE:
            self._check_issues()
            self._check_stuck(now)
        else:
            self._last_tick = now
        if (entity_id := self.entities.get(Signal.OUTDOOR_TEMP)) and (
            value := _float(self.hass.states.get(entity_id))
        ) is not None:
            self.outdoor.add(value, 60)
            hour = now.replace(minute=0, second=0, microsecond=0)
            self.outdoor_hourly.setdefault(hour, Mean()).add(value, 60)
            if self._sampling:
                self.outdoor_heating.add(value, 60)
        for area, sources in self.room_map.rooms.items():
            delta, valve, share = sample_room(
                self.hass.states.get, sources, self.room_target
            )
            if delta is not None or valve is not None:
                self.room_log.add(area, delta, valve, 60, share=share)
        if (
            self._sampling
            and (entity_id := self.entities.get(Signal.SOURCE_TEMP))
            and (value := _float(self.hass.states.get(entity_id))) is not None
        ):
            self.source_heating.add(value, 60)
        if (
            self.hourly
            and now.minute % 10 == 2
            and not self._booking
            and self._mapping_ok
            and "recorder" in self.hass.config.components
        ):
            self.spawn(self._async_book_hours(now), "book_hours")
        if self._analysis_due(now):
            self.spawn(self._async_refresh_analysis(now), "analysis")
        if self.prices is not None and self.prices.due(now):
            self.spawn(self._async_refresh_prices(now), "prices")
        if self._counter_check_due(now):
            self._counter_check_day = now.astimezone(self.tz).date()
            self.spawn(self._async_check_counters(), "counter_kinds")
        if (
            self.history_shift
            and not self._adjusting
            and now - self._started_at >= ADJUST_DELAY
            and "recorder" in self.hass.config.components
        ):
            self.spawn(self._async_adjust_history(), "adjust_history", cancel=False)
        if (
            not self.history_dense
            and self.history_imported
            and not self.history_shift
            and not self._adjusting
            and not self._filling
            and now - self._started_at >= ADJUST_DELAY
            and "recorder" in self.hass.config.components
        ):
            # After the import and its shift: rows only between existing ones.
            self.spawn(self._async_fill_history_gaps(), "fill_history")
        day_changed = self.marks.starts.get(Period.TODAY) != period_start(
            Period.TODAY, now, self.tz, self.marks.season_month
        )
        if self.marks.rollover(now, self.totals):
            if day_changed:
                self._write_diary(now)
                self._judge_spread()
                self._judge_flow()
                self._judge_rooms()
                self._update_status_finding(now)
            self.spread, self.flow, self.outdoor = Mean(), Mean(), Mean()
            self.room_log = RoomLog()
            self.outdoor_heating = Mean()
            self.source_heating = Mean()
            self.outdoor_hourly = {
                h: m
                for h, m in self.outdoor_hourly.items()
                if h >= self.window("yesterday", now)[0]
            }
            self.flow_rate = Mean()
            prune(
                self.runs, self.defrosts, now - timedelta(days=HISTORY_DAYS), self.gaps
            )
            prune_charges(self.charges, now - timedelta(days=HISTORY_DAYS))
            if self.has_charges:
                self._update_charge_finding(now)
            self._dirty = self._history_dirty = True
            self.spawn(self.async_save(), "save", cancel=False)
        elif self._dirty and (
            self._saved_at is None
            or (now - self._saved_at).total_seconds() >= SAVE_INTERVAL_SECONDS
        ):
            self.spawn(self.async_save(), "save", cancel=False)
        self._notify()

    # Repair issues: a source entity is gone or reports an unusable unit.

    def _check_issues(self) -> None:
        missing, wrong_unit = [], []
        for signal, entity_id in sorted(self.entities.items()):
            state = self.hass.states.get(entity_id)
            if state is None:
                missing.append(entity_id)
            elif signal in self.counters and unusable_energy_unit(state):
                wrong_unit.append(entity_id)
        self._set_issue("missing_entity", missing)
        self._set_issue("own_entity", self._own)
        self._set_issue("energy_unit", wrong_unit)
        stale = (
            self.hourly
            and self.booked_until is not None
            and dt_util.utcnow() - self.booked_until > HOURLY_STALE
        )
        energy = [self.entities[s] for s in self._energy]
        self._set_issue("energy_stale", energy[:1] if stale else [])
        self._set_issue(
            "source_changed",
            [] if self._mapping_ok else energy,
        )
        flow = self.entities.get(Signal.FLOW_RATE)
        verdict = self._flow_verdict or {}
        self._set_issue(
            "flow_implausible",
            [flow] if flow and self._flow_verdict else [],
            measured=str(verdict.get("measured_lph", "")),
            expected=str(verdict.get("expected_lph", "")),
        )
        self._set_issue(
            "flow_zero",
            [flow] if flow and self._zero_flow.problem else [],
            minutes=str(round(self._zero_flow.seconds / 60)),
        )
        activity = self.entities.get(Signal.ACTIVITY)
        self._set_issue(
            "activity_foreign",
            [activity] if activity and self._activity_foreign else [],
        )
        compressor = self.entities.get(Signal.COMPRESSOR)
        self._set_issue(
            "compressor_text",
            [compressor] if compressor and self._compressor_text else [],
            value=self._compressor_text or "",
        )
        swapped = self._swapped is not None and all(
            s in self.entities for s in (Signal.FLOW_TEMP, Signal.RETURN_TEMP)
        )
        self._set_issue(
            "flow_return_swapped",
            [self.entities[Signal.FLOW_TEMP], self.entities[Signal.RETURN_TEMP]]
            if swapped
            else [],
            spread=f"{abs(self._swapped or 0.0):.1f}" if swapped else "",
        )

    def _set_issue(self, key: str, entity_ids: list[str], **placeholders: str) -> None:
        if self._stopped:
            return  # unloaded or removed: the next runtime decides
        issue_id = f"{self.entry.entry_id}_{key}"
        text = ", ".join(entity_ids)
        # The first call after a (re)load always writes: the registry may
        # still hold the issue of the previous runtime (fixed under
        # Reconfigure, which reloads the entry).
        if self._issues.get(issue_id) == text:
            return
        if entity_ids:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=key,
                translation_placeholders={
                    "name": self.entry.title,
                    "entities": text,
                    **placeholders,
                },
            )
            self._issues[issue_id] = text
        else:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            self._issues[issue_id] = ""

    # Figures for the entities.

    # Prices valid now (the dated ones at this moment).
    @property
    def electricity_price(self) -> float | None:
        return value_at(self.electricity_prices, dt_util.utcnow())

    @property
    def electricity_base_price(self) -> float | None:
        return value_at(self.electricity_base_prices, dt_util.utcnow())

    @property
    def gas_price(self) -> float | None:
        return value_at(self.gas_prices, dt_util.utcnow())

    @property
    def gas_base_price(self) -> float | None:
        return value_at(self.gas_base_prices, dt_util.utcnow())

    def energy(self, period: Period) -> Totals | None:
        return self.marks.energy(period, self.totals)

    def resolution(self, *modes: Mode) -> float:
        """Step of the coarsest counter of the modes, in kWh."""
        if self.hourly:
            return 0.01  # unrounded hourly statistics
        signals = [
            s
            for m in modes
            for s in (heat_signal(self.entities, m), ELEC_SIGNALS[m], Signal.ELEC_TOTAL)
        ]
        coarse = any(s in self.entities and s not in self.decimal for s in signals)
        return 1.0 if coarse else 0.01

    def heat_coarse(self, mode: Mode) -> bool:
        """Whether the heat meter of `mode` (its own or the common one) steps
        in whole kWh: it has a reading and never showed decimals."""
        if self.hourly:
            return False  # unrounded hourly statistics
        signal = heat_signal(self.entities, mode)
        counter = self.counters.get(signal)
        return (
            signal in self.entities
            and signal not in self.decimal
            and counter is not None
            and counter.last_value is not None
        )

    def coarse_heat_modes(self) -> list[Mode]:
        """The modes whose heat meter steps in whole kWh (settings summary)."""
        return [m for m in Mode if has_heat(self.entities, m) and self.heat_coarse(m)]

    def reliable(self, totals: Totals, *modes: Mode) -> bool:
        """Whether rounding of the counters stays within 5 % of the electricity."""
        return totals.electricity(*modes) >= RELIABLE_STEPS * self.resolution(*modes)

    def _local_day(self, now: datetime, offset: int = 0) -> datetime:
        today = now.astimezone(self.tz).date()
        return local_midnight(date.fromordinal(today.toordinal() + offset), self.tz)

    def window(self, name: str, now: datetime) -> tuple[datetime, datetime]:
        """[start, end) in UTC of today, yesterday, week (7 days) or month."""
        tomorrow = self._local_day(now, 1)
        if name == "yesterday":
            return self._local_day(now, -1), self._local_day(now)
        if name == "week":
            return self._local_day(now, -6), tomorrow
        if name == "month":
            start = period_start(Period.MONTH, now, self.tz, self.marks.season_month)
            return start or tomorrow, tomorrow
        return self._local_day(now), tomorrow

    def cycles(self, name: str, now: datetime | None = None) -> CycleStats:
        now = now or dt_util.utcnow()
        start, end = self.window(name, now)
        return cycle_stats(
            self.runs,
            self.tracker.open_run,
            self.defrosts,
            self.tracker.open_defrost,
            start,
            end,
            now,
            short_seconds=self.short_seconds,
            critical_seconds=self.critical_seconds,
        )

    def starts_projection(self, now: datetime | None = None) -> StartsProjection:
        """Starts per day of the last 7 complete local days, projected to a
        year (orientation against the Fraunhofer field test, no check)."""
        now = now or dt_util.utcnow()
        days = [self._local_day(now, -k) for k in range(PROJECTION_DAYS, 0, -1)]
        gaps = list(self.gaps)
        if self.tracker.unknown_since is not None:
            gaps.append((self.tracker.unknown_since, now))
        return starts_projection(
            self.runs,
            self.tracker.open_run,
            days,
            self._local_day(now),
            self.tracker.observed_since,
            gaps,
        )

    def starts_per_year(self, now: datetime | None = None) -> StartsYear:
        """Starts of the last 12 months (counter statistics or diary), else
        projected from the last 7 days (cycling.starts_per_year)."""
        now = now or dt_util.utcnow()
        week = self.starts_projection(now)
        today = now.astimezone(self.tz).date()
        counted: tuple[int, datetime] | None = None
        if self.entities.get(Signal.STARTS_TOTAL):
            current = self.starts_total()[0]
            if self.starts_year_ago is not None and current is not None:
                ago, since = self.starts_year_ago
                if current >= ago:
                    counted = (current - ago, since)
        # Without counter statistics (none, or no state class): the starts
        # Wärmewacht counted itself, once the diary holds a year.
        if counted is None and Signal.COMPRESSOR in self.entities:
            first = today - timedelta(days=365)
            count = diary_starts(self.diary, first, today - timedelta(days=1))
            if count is not None:
                counted = (count, self._local_day(now) - timedelta(days=365))
        days = {e.get("day"): e.get("outdoor") for e in self.diary[-PROJECTION_DAYS:]}
        week_outdoor = [
            days.get((today - timedelta(days=k)).isoformat())
            for k in range(PROJECTION_DAYS, 0, -1)
        ]
        heating = self.heating_days_year
        return starts_per_year(
            week,
            last_12_months=counted,
            heating_days=None if heating is None else heating[0],
            heating_limit=None if heating is None else heating[1],
            week_outdoor=week_outdoor,
            split=self.has_activity,
        )

    def starts_total(self) -> tuple[int | None, str]:
        """Starts since commissioning (counter of the heat pump) or since setup."""
        if entity_id := self.entities.get(Signal.STARTS_TOTAL):
            value = _float(self.hass.states.get(entity_id))
            return (int(value) if value is not None else None), "heat_pump"
        if self.starts_offset:
            return self.own_starts + self.starts_offset, "since_setup_corrected"
        return self.own_starts, "since_setup"

    def cycling_problem(self, now: datetime | None = None) -> dict[str, Any]:
        """Conspicuous cycling within the last 24 hours."""
        now = now or dt_util.utcnow()
        start = now - timedelta(days=1)
        # With the defrosts: runs a defrost brought about are no cycling.
        stats = cycle_stats(
            self.runs,
            self.tracker.open_run,
            self.defrosts,
            self.tracker.open_defrost,
            start,
            now + timedelta(seconds=1),
            now,
            short_seconds=self.short_seconds,
            critical_seconds=self.critical_seconds,
        )
        defrosts = [
            *self.defrosts,
            *([self.tracker.open_defrost] if self.tracker.open_defrost else []),
        ]
        per_hour = max_starts_per_hour(
            self.runs, self.tracker.open_run, start, now, defrosts, now
        )
        triggers = cycling_triggers(
            per_hour,
            stats.critical_runs,
            stats.cycling_starts,
            starts_per_hour=self.starts_per_hour,
            critical_per_day=CRITICAL_RUNS_PER_DAY,
            starts_per_day=self.starts_per_day,
        )
        return {
            "problem": bool(triggers),
            "triggers": triggers,
            "max_starts_per_hour": per_hour,
            "starts_24h": stats.starts,
            "defrost_starts_24h": stats.defrost_starts,
            "critical_runs_24h": stats.critical_runs,
            "short_runs_24h": stats.short_runs,
        }

    # Storage.

    def as_dict(self) -> dict[str, Any]:
        return {
            "saved_at": dt_util.utcnow().isoformat(),
            "since": self.since.isoformat() if self.since else None,
            "history_imported": self.history_imported,
            "history_dense": self.history_dense,
            "history_gaps_filled": self.history_gaps_filled,
            # 0.4.4 and older read only the two flags (and during the update
            # this start, the sensors are not told apart yet).
            "history_adjusted": self.history_adjusted and not self._legacy_unshifted,
            **(
                {}
                if self._history_migrate
                else {
                    "history_done": sorted(self.history_done),
                    "history_shift": {
                        key: [hour.isoformat(), first, total]
                        for key, (hour, first, total) in self.history_shift.items()
                    },
                }
            ),
            "counters": {s.value: c.as_dict() for s, c in self.counters.items()},
            "counter_entities": {s.value: self.entities.get(s) for s in self.counters},
            "look_back_entities": self._look_back_entities,
            # Only with a boiler: removed and mapped again, it starts anew.
            **(
                {
                    "boiler_from": _iso(self.boiler_from),
                    "boiler_entities": self._boiler_entities(),
                }
                if self.has_boiler
                else {}
            ),
            "tracker": self.tracker.as_dict(),
            "totals": self.totals.as_dict(),
            "marks": self.marks.as_dict(),
            "own_starts": self.own_starts,
            "spread": self.spread.as_dict(),
            "flow": self.flow.as_dict(),
            "rooms": self.room_log.as_dict(),
            "events": dict(self.events),
            "jumps": list(self.jumps),
            "decimal": sorted(s.value for s in self.decimal),
            # Electricity of a fetch still waiting for its heat (day values).
            "pending": [[m.value, kwh, at.isoformat()] for m, kwh, at in self._pending],
            "heat_at": {m.value: at.isoformat() for m, at in self._heat_at.items()},
            "efficiency_on": self._efficiency_on,
            "starts_seen": (
                [*self._starts_seen[:2], self._starts_seen[2].isoformat()]
                if self._starts_seen
                else None
            ),
            "stuck_seconds": {k: round(v) for k, v in self._stuck_seconds.items()},
            "rise_gaps": {k: [round(g) for g in v] for k, v in self._rise_gaps.items()},
            "outdoor": self.outdoor.as_dict(),
            "outdoor_heating": self.outdoor_heating.as_dict(),
            "source_heating": self.source_heating.as_dict(),
            "outdoor_hourly": {
                h.isoformat(): m.as_dict() for h, m in self.outdoor_hourly.items()
            },
            "charge": self.charge_tracker.as_dict(),
            "last_disinfection": _iso(self.last_disinfection),
            "hot": self._hot,
            "swapped": self._swapped,
            "activity_foreign": self._activity_foreign,
            # Kept with its entity: another entity has to show "dhw" again.
            "local_speaks_dhw": self.entities.get(Signal.ACTIVITY_LOCAL)
            if self._local_speaks_dhw
            else None,
            "status": self.status.as_dict(),
            "verdict_entities": self._verdict_entities(),
            "backfill_until": _iso(self.backfill_until),
            "booked_until": _iso(self.booked_until),
            # Only once an analysis found it, with the option it depends on.
            **(
                {
                    "data_from": {
                        "at": _iso(self.data_from),
                        "analysis_from": _iso(self.analysis_from),
                    }
                }
                if self._data_from_known
                else {}
            ),
            "flow_rate": self.flow_rate.as_dict(),
            "flow_verdict": self._flow_verdict,
            "zero_flow_seconds": round(self._zero_flow.seconds),
        }

    def _restore(self, data: dict[str, Any]) -> None:
        saved_at = (
            dt_util.parse_datetime(data.get("saved_at") or "") or dt_util.utcnow()
        )
        since = data.get("since")
        self.since = dt_util.parse_datetime(since) if since else None
        self.history_imported = data.get("history_imported", False)
        self.history_dense = data.get("history_dense", False)
        self.history_gaps_filled = dict(data.get("history_gaps_filled", {}))
        if "history_done" in data:
            self.history_done = set(data["history_done"])
            self.history_shift = {
                key: (datetime.fromisoformat(hour), float(first), float(total))
                for key, (hour, first, total) in data.get("history_shift", {}).items()
            }
        elif self.history_imported:
            # Update from 0.4.4 or older (see _async_import_late).
            self._history_migrate = True
            self._legacy_unshifted = not data.get("history_adjusted", False)
        # A counter read from another entity now (reconfigured, moved to the
        # preferred form of the counter): its last reading is no baseline.
        before = data.get("counter_entities")
        for key, counter in data.get("counters", {}).items():
            signal = Signal(key)
            if signal not in self.counters or signal in self._moved:
                continue
            if before is not None and before.get(key) != self.entities.get(signal):
                continue
            self.counters[signal].restore(counter)
        self.tracker.restore(data.get("tracker", {}), saved_at)
        self.totals = Totals.from_dict(data.get("totals"))
        self.marks.restore(data.get("marks", {}))
        self.own_starts = data.get("own_starts", 0)
        self.spread = Mean.from_dict(data.get("spread"))
        self.flow = Mean.from_dict(data.get("flow"))
        self.room_log = RoomLog.from_dict(data.get("rooms"))
        self.events = dict(data.get("events", {}))
        self.jumps = list(data.get("jumps", []))
        self.decimal = {Signal(s) for s in data.get("decimal", [])}
        self._pending = [
            (Mode(m), kwh, datetime.fromisoformat(at))
            for m, kwh, at in data.get("pending", [])
        ]
        self._heat_at = {
            Mode(m): datetime.fromisoformat(at)
            for m, at in data.get("heat_at", {}).items()
        }
        self._efficiency_on = data.get("efficiency_on", False)
        if seen := data.get("starts_seen"):
            self._starts_seen = (seen[0], int(seen[1]), datetime.fromisoformat(seen[2]))
        self._stuck_seconds = {
            k: float(v) for k, v in data.get("stuck_seconds", {}).items()
        }
        self._rise_gaps = {
            k: [float(g) for g in v][-RISE_GAPS_KEPT:]
            for k, v in (data.get("rise_gaps") or {}).items()
        }
        self.outdoor = Mean.from_dict(data.get("outdoor"))
        self.outdoor_heating = Mean.from_dict(data.get("outdoor_heating"))
        self.source_heating = Mean.from_dict(data.get("source_heating"))
        self.outdoor_hourly = {
            datetime.fromisoformat(h): Mean.from_dict(m)
            for h, m in (data.get("outdoor_hourly") or {}).items()
        }
        self.charge_tracker.restore(data.get("charge", {}), saved_at, dt_util.utcnow())
        last = data.get("last_disinfection")
        self.last_disinfection = datetime.fromisoformat(last) if last else None
        self._hot = data.get("hot", False)
        self._swapped = data.get("swapped")
        self._activity_foreign = data.get("activity_foreign", False)
        self._local_speaks_dhw = data.get("local_speaks_dhw") is not None and data.get(
            "local_speaks_dhw"
        ) == self.entities.get(Signal.ACTIVITY_LOCAL)
        self.status = StatusCounter.from_dict(data.get("status"))
        self.flow_rate = Mean.from_dict(data.get("flow_rate"))
        self._flow_verdict = data.get("flow_verdict")
        self._zero_flow.seconds = float(data.get("zero_flow_seconds", 0.0))
        backfill = data.get("backfill_until")
        self.backfill_until = datetime.fromisoformat(backfill) if backfill else None
        self._look_back_entities = data.get("look_back_entities")
        # Boiler mapped (or its entities changed) after the setup: from then
        # on its energy is booked.
        if not self.has_boiler:
            self.boiler_from = None
        elif "boiler_from" in data and data.get("boiler_entities") == (
            self._boiler_entities()
        ):
            stored = data.get("boiler_from")
            self.boiler_from = dt_util.parse_datetime(stored) if stored else None
        else:
            self.boiler_from = dt_util.utcnow()
            self._dirty = True
        # Verdicts made for other entities (reconfigured since) are dropped.
        before = data.get("verdict_entities")
        if before is not None:
            now_ids = self._verdict_entities()
            if before.get("activity") != now_ids["activity"]:
                self._activity_foreign = False
                self.status = StatusCounter()
            if any(before.get(k) != now_ids[k] for k in ("flow", "return")):
                self._swapped = None
            if any(before.get(k) != now_ids[k] for k in ("flow", "return", "rate")):
                self._flow_verdict = None
                self._zero_flow.seconds = 0.0
        booked = data.get("booked_until")
        self.booked_until = datetime.fromisoformat(booked) if booked else None
        # Found with another "analysis from": the analysis finds it anew.
        stored_from = data.get("data_from")
        if isinstance(stored_from, dict) and stored_from.get("analysis_from") == _iso(
            self.analysis_from
        ):
            at = stored_from.get("at")
            self.data_from = datetime.fromisoformat(at) if at else None
            self._data_from_known = True

    def history_dict(self) -> dict[str, Any]:
        return {
            "runs": [r.as_dict() for r in self.runs],
            "defrosts": [d.as_dict() for d in self.defrosts],
            "gaps": [[lo.isoformat(), hi.isoformat()] for lo, hi in self.gaps],
            "diary": self.diary,
            "charges": [c.as_dict() for c in self.charges],
            "mode_shares": {
                hour.isoformat(): {
                    signal.value: {m.value: round(v, 4) for m, v in by_mode.items()}
                    for signal, by_mode in signals.items()
                }
                for hour, signals in sorted(self.mode_shares.items())
            },
        }

    def _restore_history(self, data: dict[str, Any]) -> None:
        self.runs = [Run.from_dict(r) for r in data.get("runs", [])]
        self.defrosts = [Defrost.from_dict(d) for d in data.get("defrosts", [])]
        self.gaps = [
            (datetime.fromisoformat(lo), datetime.fromisoformat(hi))
            for lo, hi in data.get("gaps", [])
        ]
        self.diary = list(data.get("diary", []))
        self.charges = [Charge.from_dict(c) for c in data.get("charges", [])]
        restored: dict[datetime, dict[Signal, dict[Mode, float]]] = {}
        for hour, signals in data.get("mode_shares", {}).items():
            try:
                restored[datetime.fromisoformat(hour)] = {
                    Signal(signal): {Mode(m): float(v) for m, v in by_mode.items()}
                    for signal, by_mode in signals.items()
                }
            except TypeError, ValueError:
                continue  # never block the start for one bad entry
        # Hours watched since this start are newer than the stored ones.
        self.mode_shares = {**restored, **self.mode_shares}

    async def async_save(self) -> None:
        self._saved_at = dt_util.utcnow()
        self._dirty = False
        await self._store.async_save(self.as_dict())
        if self._history_dirty:
            self._history_dirty = False
            await self._history_store.async_save(self.history_dict())
