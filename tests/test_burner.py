"""Burner starts and run time of a boiler (burner.py)."""

from datetime import UTC, date, datetime, timedelta, timezone

from custom_components.waermewacht.burner import (
    MIN_RECENT_DAYS,
    NO_BURNER_TIME,
    TOO_FEW_DAYS,
    analyse_burner,
    band_of,
    bands_as_list,
    burner_days,
    ratios_as_dict,
)

UTC = UTC
START = date(2026, 12, 1)
END = date(2026, 12, 15)  # exclusive


def hourly(
    per_hour: float, *, days: int = 14, start: date = START, skip: int = 0
) -> dict[datetime, float]:
    """`per_hour` in every hour of `days` days; `skip` hours left out at the
    start of each day."""
    found = {}
    for d in range(days):
        midnight = datetime(start.year, start.month, start.day, tzinfo=UTC) + timedelta(
            days=d
        )
        for h in range(skip, 24):
            found[midnight + timedelta(hours=h)] = per_hour
    return found


def test_recent_figures_of_the_last_7_days() -> None:
    # 2 starts and 0.5 burner hours each hour: 48 starts, 12 h a day.
    figures = analyse_burner(hourly(2), hourly(0.5), hourly(0.0), UTC, START, END)
    recent = figures.recent
    assert recent.days == 7
    assert recent.starts_per_day == 48
    assert recent.hours_per_day == 12
    assert recent.minutes_per_start == 15
    assert recent.starts_per_burner_hour == 4
    assert figures.recent_reason is None
    assert figures.days == 14


def test_starts_alone_and_hours_alone() -> None:
    only_starts = analyse_burner(hourly(1), None, {}, UTC, START, END).recent
    assert only_starts.starts_per_day == 24
    assert only_starts.hours_per_day is None
    assert only_starts.minutes_per_start is None
    only_hours = analyse_burner(None, hourly(0.25), {}, UTC, START, END).recent
    assert only_hours.hours_per_day == 6
    assert only_hours.starts_per_day is None
    assert only_hours.starts_per_burner_hour is None


def test_incomplete_days_do_not_count() -> None:
    # 19 of 24 hours (below MIN_DAY_HOURS 20): no day is complete.
    figures = analyse_burner(hourly(1, skip=5), None, {}, UTC, START, END)
    assert figures.days == 0
    assert figures.recent_reason == TOO_FEW_DAYS
    assert figures.recent.starts_per_day is None


def test_too_few_recent_days() -> None:
    # Only the first 10 days have data: the last 7 hold just 3.
    figures = analyse_burner(hourly(1, days=10), None, {}, UTC, START, END)
    assert figures.days == 10
    assert MIN_RECENT_DAYS > 3
    assert figures.recent_reason == TOO_FEW_DAYS
    assert figures.recent.starts_per_day is None


def test_with_both_counters_a_day_needs_both() -> None:
    days = burner_days(hourly(1), hourly(0.5, days=7), {}, UTC, START, END)
    assert len(days) == 7


def test_burner_hardly_ran() -> None:
    # Starts, but under half an hour of burner time in the week.
    figures = analyse_burner(hourly(1), hourly(0.001), {}, UTC, START, END)
    assert figures.recent.minutes_per_start is None
    assert figures.recent.starts_per_burner_hour is None
    assert figures.recent_reason == NO_BURNER_TIME


def test_summer_without_starts() -> None:
    figures = analyse_burner(hourly(0), hourly(0), {}, UTC, START, END)
    assert figures.recent.starts_per_day == 0
    assert figures.recent.minutes_per_start is None
    assert figures.recent_reason is None


def test_bands_of_the_outdoor_mean() -> None:
    assert band_of(-12) == (None, -5)
    assert band_of(-5) == (-5, 0)
    assert band_of(-0.1) == (-5, 0)
    assert band_of(0) == (0, 5)
    assert band_of(14.9) == (10, 15)
    assert band_of(15) == (15, None)
    assert band_of(25) == (15, None)


def test_figures_per_band() -> None:
    # First week cold (-2 °C, long runs), second week mild (12 °C, cycling).
    starts = {**hourly(0.5, days=7), **hourly(3, days=7, start=date(2026, 12, 8))}
    hours = {**hourly(0.5, days=7), **hourly(0.25, days=7, start=date(2026, 12, 8))}
    outdoor = {**hourly(-2, days=7), **hourly(12, days=7, start=date(2026, 12, 8))}
    figures = analyse_burner(starts, hours, outdoor, UTC, START, END)
    bands = bands_as_list(figures)
    assert [(b["from"], b["to"]) for b in bands] == [(-5, 0), (10, 15)]
    cold, mild = bands
    assert cold["days"] == 7
    assert cold["starts_per_day"] == 12
    assert cold["minutes_per_start"] == 60
    assert mild["starts_per_day"] == 72
    assert mild["minutes_per_start"] == 5
    assert mild["starts_per_burner_hour"] == 12


def test_days_without_outdoor_mean_are_in_no_band() -> None:
    outdoor = hourly(5, days=14, skip=6)  # 18 valid hours a day
    figures = analyse_burner(hourly(1), None, outdoor, UTC, START, END)
    assert figures.bands == []
    assert figures.recent.starts_per_day == 24


def test_local_days() -> None:
    # Days are local: in UTC+1 the first local day starts at 23:00 UTC.
    tz = timezone(timedelta(hours=1))
    starts = hourly(1, days=15, start=date(2026, 11, 30))
    days = burner_days(starts, None, {}, tz, START, END)
    assert days[0].day == START
    assert days[0].starts == 24


def test_as_dict_rounds() -> None:
    figures = analyse_burner(hourly(1), hourly(1 / 3), {}, UTC, START, END)
    found = ratios_as_dict(figures.recent)
    assert found["starts_per_day"] == 24
    assert found["hours_per_day"] == 8
    assert found["minutes_per_start"] == 20
    assert found["starts_per_burner_hour"] == 3
