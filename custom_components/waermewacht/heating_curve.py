"""Heating curve as a figure: flow temperature at 0 °C outdoors. Pure Python.

docs/GESUNDHEITSCHECK.md 4.5. The flow temperature decides the ratio more
than any other setting; a steep heating curve is the most common avoidable
loss. This is a figure for comparison (with the previous season, after a
change of the curve), not a finding: there is no sourced limit.

From the long-term statistics, hour by hour:
- An hour counts when it brought heating heat (at least MIN_HOUR_KWH) and no
  hot water or cooling heat: a hot water charge raises the flow to 50 °C and
  more, so hours with one are left out entirely. Nor running electricity of
  hot water or cooling: without a heat meter of its own the charge shows
  only there (issue #25: a Vaillant whose hot water heat was missing).
- Per local day: the mean of the counted hours' flow temperature, weighted
  with their heating heat, against the day's mean outdoor temperature (as in
  curve.daily_samples, at least 20 valid hourly values). A day needs at least
  MIN_DAY_HOURS counted hours.
- A least-squares line through the days; its value at 0 °C is the figure,
  its slope the steepness of the curve (K flow per K outdoor, negative). At
  least MIN_DAYS days spanning MIN_SPREAD K, otherwise unknown with reasons.
- Outliers stay out of the line (waermewacht/integration#10: the first
  weeks of a new heat pump, screed drying, a fault): a Theil-Sen line (the
  median of the pairwise slopes, robust against up to ~29 % outliers) finds
  them, a day more than OUTLIER_FACTOR robust deviations (1.4826 x median
  absolute residual), and at least OUTLIER_MIN_K, away from it is left out;
  the least-squares line goes through the rest. Only when at least MIN_DAYS
  days remain; the chart shows the left-out days pale.

The hourly flow mean includes the pauses of a run within the hour, so the
figure is a little below the set curve; it compares like with like between
seasons of the same installation.

A sensor in the heating circuit (after a buffer or a mixing valve, gas mode
option "flow_in_circuit") needs no heat per hour: hot water charges do not
reach it, and with a buffer or solar thermal the burner hours are not the
heating hours. Then an hour counts when the circuit ran by its flow alone
(circuit_flow_curve): an hourly mean of at least CIRCUIT_MIN_FLOW, clearly
above room and standby level (own assumption), on a day below the heating
limit CIRCUIT_DAY_BELOW (G20/15 of VDI 3807: a circuit off in summer can
read a warm boiler room). All such hours weigh the same; the other rules
are the same.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime, tzinfo
from typing import Any

from .curve import daily_samples
from .degree_days import G20_15
from .energy import Kind, Totals
from .heat_load import fit_line
from .model import Mode

MIN_HOUR_KWH = 0.3  # heating heat an hour needs to count
MIN_HOURS_PER_DAY = 2  # counted hours a day needs
MIN_DAYS = 14
MIN_SPREAD = 6.0  # K between the coldest and warmest counted day
AT_OUTDOOR = 0.0  # °C, where the figure is read off the line
FLOW_MIN = 10.0  # °C, plausible hourly flow means
FLOW_MAX = 80.0
# Heating circuit sensor: the circuit ran in an hour with at least this mean
# flow (own assumption), on a day with a lower outdoor mean than this.
CIRCUIT_MIN_FLOW = 25.0
CIRCUIT_DAY_BELOW = G20_15.limit

# Outliers (own assumptions): farther from the robust line than this many
# robust standard deviations, and at least this many kelvin.
OUTLIER_FACTOR = 3.0
OUTLIER_MIN_K = 4.0
# The Theil-Sen slope over at most this many days (pairs grow with n²; a
# season holds up to ~250 heating days, ~31,000 pairs): every n-th day.
THEIL_SEN_MAX_DAYS = 400

TOO_FEW_DAYS = "too_few_days"
SPREAD_TOO_SMALL = "spread_too_small"


@dataclass(frozen=True)
class FlowDay:
    day: date
    mean_outdoor: float
    flow: float  # heat-weighted mean flow of the counted hours
    outlier: bool = False  # left out of the line (_curve)


@dataclass(frozen=True)
class FlowCurve:
    """Flow temperature over outdoor temperature of one period."""

    days: tuple[FlowDay, ...]  # all of them, outliers marked
    at_zero: float | None  # °C flow at AT_OUTDOOR, None with reasons
    slope: float | None  # K flow per K outdoor
    r_squared: float | None
    spread: float | None  # K between the coldest and warmest day
    reasons: tuple[str, ...] = field(default=())


def _counts(totals: Totals) -> bool:
    return totals.get(Kind.HEAT, Mode.HEATING) >= MIN_HOUR_KWH and all(
        totals.get(kind, mode) <= 0
        for kind in (Kind.HEAT, Kind.ELEC)
        for mode in (Mode.DHW, Mode.COOLING)
    )


def heating_weights(hours: Mapping[datetime, Totals]) -> dict[datetime, float]:
    """Heating heat of the hours that count (enough of it, nothing else)."""
    return {
        hour: totals.get(Kind.HEAT, Mode.HEATING)
        for hour, totals in hours.items()
        if _counts(totals)
    }


def circuit_weights(flow: Mapping[datetime, float]) -> dict[datetime, float]:
    """Hours the heating circuit ran, by its flow alone; all weigh the same."""
    return {hour: 1.0 for hour, value in flow.items() if value >= CIRCUIT_MIN_FLOW}


def _weighted_days(
    weights: Mapping[datetime, float],
    flow: Mapping[datetime, float],
    outdoor: Mapping[datetime, float],
    tz: tzinfo,
    below: float | None = None,
) -> list[FlowDay]:
    """Days with enough counted hours (and a mean below `below`)."""
    weighted: dict[date, list[tuple[float, float]]] = {}
    for hour, weight in weights.items():
        value = flow.get(hour)
        if value is None or not FLOW_MIN <= value <= FLOW_MAX:
            continue
        weighted.setdefault(hour.astimezone(tz).date(), []).append((value, weight))
    result = []
    for sample in daily_samples({}, outdoor, tz):
        rows = weighted.get(sample.day, [])
        if len(rows) < MIN_HOURS_PER_DAY:
            continue
        if below is not None and sample.mean_outdoor >= below:
            continue
        total = sum(w for _, w in rows)
        result.append(
            FlowDay(
                day=sample.day,
                mean_outdoor=sample.mean_outdoor,
                flow=sum(v * w for v, w in rows) / total,
            )
        )
    return result


def flow_days(
    hours: Mapping[datetime, Totals],
    flow: Mapping[datetime, float],
    outdoor: Mapping[datetime, float],
    tz: tzinfo,
) -> list[FlowDay]:
    """Days with enough heating-only hours, with their outdoor mean."""
    return _weighted_days(heating_weights(hours), flow, outdoor, tz)


def circuit_flow_days(
    flow: Mapping[datetime, float], outdoor: Mapping[datetime, float], tz: tzinfo
) -> list[FlowDay]:
    """Days below the heating limit with enough hours of a running circuit."""
    return _weighted_days(
        circuit_weights(flow), flow, outdoor, tz, below=CIRCUIT_DAY_BELOW
    )


def flow_curve(
    hours: Mapping[datetime, Totals],
    flow: Mapping[datetime, float],
    outdoor: Mapping[datetime, float],
    tz: tzinfo,
) -> FlowCurve:
    """The curve from the heating-only hours, weighted with their heat."""
    return _curve(flow_days(hours, flow, outdoor, tz))


def circuit_flow_curve(
    flow: Mapping[datetime, float], outdoor: Mapping[datetime, float], tz: tzinfo
) -> FlowCurve:
    """The curve of a sensor in the heating circuit, from its running hours."""
    return _curve(circuit_flow_days(flow, outdoor, tz))


def _curve(days: list[FlowDay]) -> FlowCurve:
    temps = [d.mean_outdoor for d in days]
    spread = max(temps) - min(temps) if temps else None
    reasons = []
    if len(days) < MIN_DAYS:
        reasons.append(TOO_FEW_DAYS)
    if spread is None or spread < MIN_SPREAD:
        reasons.append(SPREAD_TOO_SMALL)
    if reasons:
        return FlowCurve(tuple(days), None, None, None, spread, tuple(reasons))
    days = mark_outliers(days)
    kept = [d for d in days if not d.outlier]
    a, b, r2 = fit_line([(d.mean_outdoor, d.flow) for d in kept])
    return FlowCurve(tuple(days), a + b * AT_OUTDOOR, b, r2, spread)


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    return ordered[mid] if n % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def theil_sen(points: list[tuple[float, float]]) -> tuple[float, float] | None:
    """Robust line y = a + b·x: b the median of the pairwise slopes, a the
    median of y - b·x. None without two distinct x values."""
    step = max(1, -(-len(points) // THEIL_SEN_MAX_DAYS))
    sample = points[::step]
    slopes = [
        (y2 - y1) / (x2 - x1)
        for i, (x1, y1) in enumerate(sample)
        for x2, y2 in sample[i + 1 :]
        if x2 != x1
    ]
    if not slopes:
        return None
    b = _median(slopes)
    return _median([y - b * x for x, y in points]), b


def mark_outliers(days: list[FlowDay]) -> list[FlowDay]:
    """The days with those far from the robust line marked; unchanged when
    fewer than MIN_DAYS would remain or the days span less than MIN_SPREAD."""
    line = theil_sen([(d.mean_outdoor, d.flow) for d in days])
    if line is None:
        return days
    a, b = line
    residuals = [d.flow - (a + b * d.mean_outdoor) for d in days]
    mad = _median([abs(r) for r in residuals])
    limit = max(OUTLIER_MIN_K, OUTLIER_FACTOR * 1.4826 * mad)
    marked = [
        replace(d, outlier=abs(r) > limit) for d, r in zip(days, residuals, strict=True)
    ]
    kept = [d.mean_outdoor for d in marked if not d.outlier]
    if len(kept) < MIN_DAYS or max(kept) - min(kept) < MIN_SPREAD:
        return days
    return marked


def flow_curve_points(
    result: FlowCurve, *, outliers: bool = False
) -> list[list[float]]:
    """[outdoor, flow] of each day behind the line (the card's chart), or
    with `outliers` of each day left out of it."""
    return [
        [round(d.mean_outdoor, 1), round(d.flow, 1)]
        for d in result.days
        if d.outlier == outliers
    ]


def flow_curve_as_dict(result: FlowCurve) -> dict[str, Any]:
    def r(value: float | None, digits: int) -> float | None:
        return None if value is None else round(value, digits)

    return {
        "at_zero": r(result.at_zero, 1),
        "slope": r(result.slope, 2),
        "r_squared": r(result.r_squared, 2),
        "days": sum(1 for d in result.days if not d.outlier),
        "outliers": sum(1 for d in result.days if d.outlier),
        "spread": r(result.spread, 1),
        "reasons": list(result.reasons),
    }
