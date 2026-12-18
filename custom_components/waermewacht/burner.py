"""Burner starts and run time of a gas or oil boiler (gas mode). Pure Python,
no HA imports.

From the long-term statistics of up to two counters of the boiler: burner
starts (a count) and burner hours (converted to hours by the runtime). Asked
for in the simon42 forum (threads 95087, 93102): "too many starts?", with
starts per burner hour, run time per start and their relation to the outdoor
temperature.

No verdict: the published guide values for condensing boilers range from
about 1 to 10 starts per burner hour, without measurement data behind them
(docs/ENTWICKLUNG.md, "Brennerstarts"). The figures are shown as they are,
and per band of the daily outdoor mean, because a boiler whose smallest
output is above the demand of a mild day must cycle on such days.

- Recent figures: the last RECENT_DAYS complete local days of the window;
  at least MIN_RECENT_DAYS of them must be complete, else unknown.
- A day is complete for a counter with at least MIN_DAY_HOURS hourly rows
  (as the degree days); with both counters, both must be complete.
- Bands: complete days with a valid daily outdoor mean (MIN_DAY_HOURS valid
  hourly means) over the whole window, in steps of BAND_WIDTH kelvin.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

from .degree_days import MIN_DAY_HOURS, valid_outdoor

RECENT_DAYS = 7
MIN_RECENT_DAYS = 4  # own assumption: a week with a few gaps still tells
# Hourly changes above these are a glitch or a replaced counter and are left
# out (plausible.plausible_hours): a start a minute, a burner running the
# whole hour (with a margin for rows written a little late).
MAX_STARTS_PER_HOUR = 60.0
MAX_HOURS_PER_HOUR = 1.1
# Below this much burner time the ratios are not shown (a few minutes give
# a huge, meaningless "starts per burner hour"; own assumption).
MIN_BURNER_HOURS = 0.5
# Bands of the daily outdoor mean: below -5 °C, -5 to 0 … 10 to 15, 15 and up.
BAND_WIDTH = 5
BAND_LOW = -5
BAND_HIGH = 15

# Why a recent figure is unknown.
TOO_FEW_DAYS = "too_few_days"
NO_BURNER_TIME = "no_burner_time"


@dataclass(frozen=True)
class BurnerDay:
    """One complete local day."""

    day: date
    starts: float | None  # None without the starts counter
    hours: float | None  # None without the hours counter
    outdoor: float | None  # daily mean, None if not enough valid hours


@dataclass(frozen=True)
class Ratios:
    """Figures of a set of days."""

    days: int
    starts_per_day: float | None
    hours_per_day: float | None
    minutes_per_start: float | None
    starts_per_burner_hour: float | None


@dataclass(frozen=True)
class BurnerBand:
    """Days whose outdoor mean lies in [low, high); None is open."""

    low: int | None
    high: int | None
    ratios: Ratios


@dataclass(frozen=True)
class BurnerFigures:
    recent: Ratios
    recent_reason: str | None
    bands: list[BurnerBand]
    days: int  # complete days in the window


def ratios(days: list[BurnerDay]) -> Ratios:
    """Sums of the days and the ratios between them."""
    count = len(days)
    starts = (
        sum(d.starts for d in days if d.starts is not None)
        if days and days[0].starts is not None
        else None
    )
    hours = (
        sum(d.hours for d in days if d.hours is not None)
        if days and days[0].hours is not None
        else None
    )
    timed = hours is not None and hours >= MIN_BURNER_HOURS
    return Ratios(
        days=count,
        starts_per_day=starts / count if count and starts is not None else None,
        hours_per_day=hours / count if count and hours is not None else None,
        minutes_per_start=(
            hours * 60 / starts if timed and starts and hours is not None else None
        ),
        starts_per_burner_hour=(
            starts / hours if timed and starts is not None and hours else None
        ),
    )


def burner_days(
    starts: Mapping[datetime, float] | None,
    hours: Mapping[datetime, float] | None,
    outdoor: Mapping[datetime, float],
    tz: tzinfo,
    start: date,
    end: date,
) -> list[BurnerDay]:
    """Complete local days in [start, end), oldest first."""
    counters = [c for c in (starts, hours) if c is not None]
    if not counters:
        return []

    def by_day(hourly: Mapping[datetime, float]) -> dict[date, list[float]]:
        found: dict[date, list[float]] = defaultdict(list)
        for hour, value in hourly.items():
            found[hour.astimezone(tz).date()].append(value)
        return found

    starts_days = by_day(starts) if starts is not None else None
    hours_days = by_day(hours) if hours is not None else None
    outdoor_days = by_day({h: v for h, v in outdoor.items() if valid_outdoor(v)})
    days: list[BurnerDay] = []
    day = start
    while day < end:
        values = [
            found.get(day, [])
            for found in (starts_days, hours_days)
            if found is not None
        ]
        if all(len(v) >= MIN_DAY_HOURS for v in values):
            temps = outdoor_days.get(day, [])
            days.append(
                BurnerDay(
                    day=day,
                    starts=sum(starts_days[day]) if starts_days is not None else None,
                    hours=sum(hours_days[day]) if hours_days is not None else None,
                    outdoor=(
                        sum(temps) / len(temps) if len(temps) >= MIN_DAY_HOURS else None
                    ),
                )
            )
        day += timedelta(days=1)
    return days


def band_of(outdoor: float) -> tuple[int | None, int | None]:
    """The band [low, high) of a daily outdoor mean; None is open."""
    if outdoor < BAND_LOW:
        return None, BAND_LOW
    if outdoor >= BAND_HIGH:
        return BAND_HIGH, None
    low = BAND_LOW + math.floor((outdoor - BAND_LOW) / BAND_WIDTH) * BAND_WIDTH
    return low, low + BAND_WIDTH


def analyse_burner(
    starts: Mapping[datetime, float] | None,
    hours: Mapping[datetime, float] | None,
    outdoor: Mapping[datetime, float],
    tz: tzinfo,
    start: date,
    end: date,
) -> BurnerFigures:
    """Recent figures and bands over the window [start, end)."""
    days = burner_days(starts, hours, outdoor, tz, start, end)
    recent_from = end - timedelta(days=RECENT_DAYS)
    recent_days = [d for d in days if d.day >= recent_from]
    recent = ratios(recent_days)
    reason = None
    if len(recent_days) < MIN_RECENT_DAYS:
        recent = ratios([])
        reason = TOO_FEW_DAYS
    elif (
        hours is not None
        and starts is not None
        and recent.minutes_per_start is None
        and recent.starts_per_day
    ):
        reason = NO_BURNER_TIME
    grouped: dict[tuple[int | None, int | None], list[BurnerDay]] = defaultdict(list)
    for day in days:
        if day.outdoor is not None:
            grouped[band_of(day.outdoor)].append(day)
    bands = [
        BurnerBand(low, high, ratios(grouped[(low, high)]))
        for low, high in sorted(
            grouped, key=lambda b: -math.inf if b[0] is None else b[0]
        )
    ]
    return BurnerFigures(
        recent=recent, recent_reason=reason, bands=bands, days=len(days)
    )


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def ratios_as_dict(found: Ratios) -> dict[str, Any]:
    return {
        "days": found.days,
        "starts_per_day": _round(found.starts_per_day, 1),
        "hours_per_day": _round(found.hours_per_day, 2),
        "minutes_per_start": _round(found.minutes_per_start, 1),
        "starts_per_burner_hour": _round(found.starts_per_burner_hour, 2),
    }


def bands_as_list(figures: BurnerFigures) -> list[dict[str, Any]]:
    """The bands as an attribute: outdoor from/to (°C, None is open)."""
    return [
        {"from": band.low, "to": band.high, **ratios_as_dict(band.ratios)}
        for band in figures.bands
    ]
