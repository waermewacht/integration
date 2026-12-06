"""Compressor runs and defrosts from on/off and activity states.

Pure Python, no Home Assistant imports. Unknown states (`None`: the source is
unavailable or Home Assistant restarts) never start, end or split anything:
the last known state holds, and a long gap only marks the affected run as
uncertain. A run that was already going when first seen is not a start.

Backup heater energy during a defrost belongs to the defrost
(`RunTracker.defrost_at`), per mode it was booked to. Counters report a moment
late: energy up to DEFROST_LATE after the end still counts. Own assumption
from one observed defrost (EMS-ESP, 0.01 kWh, values every 20-40 s): the last
step came 50 s after the heater went off, in the same second as the change
back to hot water.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

from .const import GAP_TOLERANCE_SECONDS
from .model import Activity, Mode

# Backup heater energy up to this long after a defrost still belongs to it.
DEFROST_LATE = timedelta(minutes=2)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


@dataclass
class Run:
    """One compressor run from on to off."""

    start: datetime
    end: datetime | None = None
    counted: bool = True  # the start was observed: it is a compressor start
    uncertain: bool = False  # a long gap hides the real start or end
    # Seconds per activity while running (a run may switch heating -> DHW).
    activity_seconds: dict[str, float] = field(default_factory=dict)

    # None denotes old storage without a start classification.
    defrost_start: bool | None = None

    def seconds(self, now: datetime) -> float:
        return ((self.end or now) - self.start).total_seconds()

    def as_dict(self) -> dict[str, Any]:
        return {
            "start": self.start.isoformat(),
            "end": _iso(self.end),
            "counted": self.counted,
            "uncertain": self.uncertain,
            "activity_seconds": dict(self.activity_seconds),
            "defrost_start": self.defrost_start,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Run:
        return cls(
            start=datetime.fromisoformat(data["start"]),
            end=_dt(data.get("end")),
            counted=data.get("counted", True),
            uncertain=data.get("uncertain", False),
            activity_seconds=dict(data.get("activity_seconds", {})),
            defrost_start=data.get("defrost_start"),
        )


@dataclass
class Defrost:
    """One defrost, from the activity switching to defrost until it leaves it."""

    start: datetime
    end: datetime | None = None
    # Backup heater energy during the defrost per mode (Mode value -> kWh).
    aux_kwh: dict[str, float] = field(default_factory=dict)

    def add_aux(self, mode: Mode, kwh: float) -> None:
        self.aux_kwh[mode.value] = self.aux_kwh.get(mode.value, 0.0) + kwh

    def aux(self, mode: Mode) -> float:
        return self.aux_kwh.get(mode.value, 0.0)

    def as_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"start": self.start.isoformat(), "end": _iso(self.end)}
        if self.aux_kwh:
            data["aux_kwh"] = dict(self.aux_kwh)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Defrost:
        return cls(
            start=datetime.fromisoformat(data["start"]),
            end=_dt(data.get("end")),
            aux_kwh={k: float(v) for k, v in data.get("aux_kwh", {}).items()},
        )


def defrost_aux_by_day(
    defrosts: Iterable[Defrost], mode: Mode, tz: tzinfo
) -> dict[date, float]:
    """Backup heater energy of the mode during defrosts per local day (of
    the defrost start); days without any are left out."""
    days: dict[date, float] = {}
    for defrost in defrosts:
        if (kwh := defrost.aux(mode)) > 0:
            day = defrost.start.astimezone(tz).date()
            days[day] = days.get(day, 0.0) + kwh
    return days


@dataclass
class RunTracker:
    """Follow the compressor state and the activity of one heat pump."""

    gap_tolerance: float = GAP_TOLERANCE_SECONDS
    compressor: bool | None = None  # last known state
    activity: Activity | None = None  # last known activity
    activity_since: datetime | None = None  # None while the activity is unknown
    activity_unknown_since: datetime | None = None
    unknown_since: datetime | None = None  # compressor state unknown since
    last_on: datetime | None = None  # end of the latest run
    last_mode: Mode | None = None  # latest heating/DHW/cooling activity
    open_run: Run | None = None
    open_defrost: Defrost | None = None
    # First known compressor state: runs and starts are complete from here.
    observed_since: datetime | None = None
    # Gaps longer than the tolerance (start, end) since they were last taken
    # (take_gaps); not stored here, the runtime keeps them with the runs.
    gaps: list[tuple[datetime, datetime]] = field(default_factory=list)
    # The latest ended defrost, for late backup heater energy (not stored:
    # after a restart DEFROST_LATE has passed anyway).
    last_defrost: Defrost | None = None

    @property
    def mode(self) -> Mode | None:
        """Mode energy belongs to now (a defrost belongs to the mode before)."""
        if self.activity is not None and self.activity.mode is not None:
            return self.activity.mode
        return self.last_mode

    def was_running_since(self, since: datetime | None) -> bool:
        """Whether the compressor ran at any time after `since`."""
        if self.compressor or self.open_run is not None:
            return True
        return since is not None and self.last_on is not None and self.last_on > since

    def set_compressor(self, on: bool | None, at: datetime) -> Run | None:
        """Process a compressor state; returns a run that ended."""
        if on is None:
            if self.unknown_since is None:
                self.unknown_since = at
            return None
        gap = (at - self.unknown_since).total_seconds() if self.unknown_since else 0.0
        long_gap = gap > self.gap_tolerance
        if long_gap and self.unknown_since is not None:
            self.gaps.append((self.unknown_since, at))
        self.unknown_since = None
        if self.observed_since is None:
            self.observed_since = at
        if on:
            if self.open_run is not None:
                self.open_run.uncertain |= long_gap
            else:
                # Seen for the first time while running: no observed start.
                counted = self.compressor is False
                self.open_run = Run(
                    start=at,
                    counted=counted,
                    uncertain=long_gap,
                    defrost_start=self._defrost_start(at),
                )
                if self.activity_since is not None:
                    self.activity_since = at
            self.compressor = True
            return None
        self.compressor = False
        run = self.open_run
        if run is None:
            return None
        self._accumulate(at)
        run.end = at
        run.uncertain |= long_gap
        self.open_run = None
        self.last_on = at
        return run

    def _defrost_start(self, at: datetime) -> bool:
        return self.activity is Activity.DEFROST and (
            self.activity_unknown_since is None
            or (at - self.activity_unknown_since).total_seconds() <= self.gap_tolerance
        )

    def set_activity(self, activity: Activity | None, at: datetime) -> Defrost | None:
        """Process an activity; returns a defrost that ended."""
        self._accumulate(at)
        if activity is None:
            # Keep the last known activity: defrost -> unknown -> defrost is one.
            self.activity_since = None
            if self.activity_unknown_since is None:
                self.activity_unknown_since = at
            return None
        self.activity_unknown_since = None
        previous = self.activity
        self.activity, self.activity_since = activity, at
        # Equal-time source updates can arrive in either order. Only correct
        # a start at this exact instant, never a run entering defrost later.
        if self.open_run is not None and self.open_run.start == at:
            self.open_run.defrost_start = activity is Activity.DEFROST
        if activity.mode is not None:
            self.last_mode = activity.mode
        if activity is Activity.DEFROST and previous is not Activity.DEFROST:
            self.open_defrost = Defrost(start=at)
            return None
        if activity is not Activity.DEFROST and self.open_defrost is not None:
            defrost, self.open_defrost = self.open_defrost, None
            defrost.end = at
            self.last_defrost = defrost
            return defrost
        return None

    def defrost_at(
        self, at: datetime, late: timedelta = DEFROST_LATE
    ) -> Defrost | None:
        """The defrost that energy arriving at `at` belongs to: the running
        one, or the latest if it ended at most `late` before."""
        if self.open_defrost is not None:
            return self.open_defrost
        last = self.last_defrost
        if last is not None and last.end is not None and at <= last.end + late:
            return last
        return None

    def take_gaps(self) -> list[tuple[datetime, datetime]]:
        """The gaps found since the last call (and forget them here)."""
        gaps, self.gaps = self.gaps, []
        return gaps

    def tick(self, at: datetime) -> None:
        """Bring the activity time of the open run up to `at`."""
        self._accumulate(at)

    def source_gap(self, since: datetime, at: datetime) -> bool:
        """Mark the open run uncertain when another source of the heat pump
        has been missing since `since` for longer than the gap tolerance.

        A source can fail while the compressor state keeps its last reading
        (a cloud integration whose local values freeze): the run then looks
        longer than it was. Only a gap that began during the run counts, so
        a meter that has been gone for days does not taint every run.
        Returns whether the run was marked now.
        """
        run = self.open_run
        if run is None or run.uncertain or since < run.start:
            return False
        if (at - since).total_seconds() <= self.gap_tolerance:
            return False
        run.uncertain = True
        return True

    def _accumulate(self, at: datetime) -> None:
        if self.activity is None or self.activity_since is None:
            return
        if self.open_run is not None and at > self.activity_since:
            seconds = (at - self.activity_since).total_seconds()
            key = self.activity.value
            self.open_run.activity_seconds[key] = (
                self.open_run.activity_seconds.get(key, 0.0) + seconds
            )
        self.activity_since = at

    def as_dict(self) -> dict[str, Any]:
        return {
            "compressor": self.compressor,
            "activity": self.activity.value if self.activity else None,
            "activity_since": _iso(self.activity_since),
            "unknown_since": _iso(self.unknown_since),
            "activity_unknown_since": _iso(self.activity_unknown_since),
            "last_on": _iso(self.last_on),
            "last_mode": self.last_mode.value if self.last_mode else None,
            "open_run": self.open_run.as_dict() if self.open_run else None,
            "open_defrost": self.open_defrost.as_dict() if self.open_defrost else None,
            "observed_since": _iso(self.observed_since),
        }

    def restore(self, data: dict[str, Any], saved_at: datetime) -> None:
        """Restore after a restart; the time since `saved_at` counts as a gap."""
        self.compressor = data.get("compressor")
        activity = data.get("activity")
        self.activity = Activity(activity) if activity else None
        # The activity is unknown until the source reports again.
        self.activity_since = None
        self.activity_unknown_since = (
            _dt(data.get("activity_unknown_since")) or saved_at
        )
        self.unknown_since = _dt(data.get("unknown_since")) or saved_at
        self.last_on = _dt(data.get("last_on"))
        last_mode = data.get("last_mode")
        self.last_mode = Mode(last_mode) if last_mode else None
        run = data.get("open_run")
        self.open_run = Run.from_dict(run) if run else None
        defrost = data.get("open_defrost")
        self.open_defrost = Defrost.from_dict(defrost) if defrost else None
        # Missing in books of 0.4.5 and older (the runtime estimates it).
        self.observed_since = _dt(data.get("observed_since"))


COMPRESSOR = "compressor"
ACTIVITY = "activity"


def replay(
    events: Iterable[tuple[datetime, str, bool | Activity | None]],
) -> tuple[RunTracker, list[Run], list[Defrost]]:
    """Run recorded states through a fresh tracker (backfill after setup).

    `events` are (time, COMPRESSOR | ACTIVITY, value), value None while
    unknown; they are applied sorted by time. A compressor already on at the
    first state is a run going when first seen, so it is no start - as at a
    live setup.
    """
    tracker = RunTracker()
    runs: list[Run] = []
    defrosts: list[Defrost] = []
    for at, kind, value in sorted(events, key=lambda e: (e[0], e[1] != ACTIVITY)):
        if kind == ACTIVITY:
            activity = value if isinstance(value, Activity) else None
            if (defrost := tracker.set_activity(activity, at)) is not None:
                defrosts.append(defrost)
        else:
            on = value if isinstance(value, bool) else None
            if (run := tracker.set_compressor(on, at)) is not None:
                runs.append(run)
    return tracker, runs, defrosts
