"""Hourly changes of a meter from the long-term statistics: implausible hours.

Pure Python, no Home Assistant imports. The live counters (counter.py) check
every reading; changes read back from the statistics (look-back before the
setup, hourly booking, gas counters, house meters for the allocation) are
checked here (rule in plausible_hours, same as in Tarifwacht and
Einspeisewacht; only the small step backs of `dip_kwh` are Wärmewacht's).

Left-out hours are missing hours for the caller, never 0.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta

HOUR = timedelta(hours=1)


def plausible_hours(
    rows: Iterable[tuple[datetime, float, float | None]],
    max_kwh: float,
    dip_kwh: float = 0.0,
) -> tuple[dict[datetime, float], list[datetime]]:
    """Hourly changes of a meter (start, change in kWh, state of the row;
    in order) split into the plausible ones and the hours left out.

    The bound is `max_kwh` per hour since the previous row: while Home
    Assistant was off, the recorder writes no rows, and the first row
    afterwards holds the whole gap (the first row of the series: one hour).
    Left out:

    - more than the bound: a unit glitch of the source, e.g. Wh reported as
      kWh for a moment (state 107 -> 109851.5);
    - less than 0: the sum restarted (meter replaced or reset in the
      statistics);
    - the fall back after such a jump (109851.5 -> 110.131): Home Assistant
      takes the fall for a new meter cycle and adds the whole reading to the
      sum, which can stay under the bound. Also when the wrong reading lasted
      a few hours: until the state falls below the jump's, the fall back is
      still expected (a row without a state ends the wait).

    A state that falls without a jump before (meter reset to 0) stays. Same
    rule in Tarifwacht (lookback.plausible_hours), Wärmewacht
    (plausible.plausible_hours) and Einspeisewacht (report.plausible_hours);
    only the bound per hour differs.

    `dip_kwh` (heat pump counters only): a step back of at most this much in
    all is no restarted sum but a dip, as in the live counter (counter.py,
    CounterEvent.DIP). Heat counters subtract the heat a defrost takes from
    the house, and an hour that ends a run with a defrost is negative in all
    (a few tenths of a kWh). The hour stays with 0, and the following hours
    book only what rises above the level before the dip: the net heat. The
    electricity of the hour is no longer dropped with it (drop_together); with
    no heat left it counts as standby (by_hour), a few hours a week at most.
    A larger step back in all is left out as before, and so is the fall back
    after a jump.
    """
    kept: dict[datetime, float] = {}
    left_out: list[datetime] = []
    jump_state: float | None = None
    previous: datetime | None = None
    # Below the level before a dip (≤ 0): taken from the next rises.
    dip = 0.0
    for hour, change, state in rows:
        hours = 1.0 if previous is None else (hour - previous) / HOUR
        previous = hour
        bound = max_kwh * max(hours, 1.0)
        back = jump_state is not None and state is not None and state < jump_state
        if (change < 0 and dip + change < -dip_kwh) or change > bound or back:
            left_out.append(hour)
            jump_state = state if change > bound else None
            dip = 0.0
        else:
            if change < 0:
                dip += change
                change = 0.0
            elif dip < 0:
                taken = min(change, -dip)
                dip += taken
                change -= taken
            kept[hour] = change
            # A wrong reading may last a few hours: the fall back comes later.
            if state is None:
                jump_state = None
    return kept, left_out
