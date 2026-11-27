"""Health check 4.13: conspicuous status messages. Pure Python, no HA imports.

The activity entity of some heat pumps also reports protection functions,
faults and waits, mostly self-made status templates under a manual mapping
("Durchflussüberwachung", "Hochdrucksicherung", "Schaltspielsperre"), but
also the Bosch PointT "alarm". Wärmewacht knows none of them as a mode: they
count as "other" and the energy stays with the mode before. This rule counts
how often each such text was entered and flags protection and fault
messages that come back again and again (seen 2026-11: "Durchfluss-
überwachung" once per heating cycle for days).

- Entered: the text of the activity entity changes to it from another
  known text. Unknown and unavailable in between change nothing, so a
  restart (unavailable -> unknown -> the same text) is no entry, and the
  first text after the setup neither. Counted per local day; the last
  WINDOW_DAYS days (today included) are kept, at most MAX_TEXTS texts a day
  (more go under OVERFLOW) of at most MAX_LENGTH characters.
- Only texts that carry no mode (Activity.OTHER) are counted.
- Before a defrost: a protection entry waits up to BEFORE_DEFROST and is
  not counted when a defrost starts in that time (seen 2026-11 on a
  Dimplex-like controller: "Durchflussüberwachung" in about 95 % of the
  cases directly before "Abtauen", compressor running: a normal phase of
  the defrost, not a fault). At most one waiting entry per text: entered
  again before, the first one counts (the status ended without a defrost).
  Waiting entries live in memory only; one still open at a restart is
  dropped. Waits and unclassified texts count at once, as before.
- With the compressor running throughout: a protection entry entered while
  the compressor runs, and left again before it stopped, is not counted
  (simon42 95035 #362: the manufacturer calls "Durchflussüberwachung"
  normal as long as the compressor stays on; a protection function that
  matters stops the compressor). Unknown compressor states change nothing.
- Faults (FAULT words: "Störung", "Fehler", "Alarm", ...) count at once and
  always, whatever the compressor and a defrost do; the finding counts them
  with the protection entries.
- Kind by words (lower case, umlauts as ae/oe/ue, "-" and "_" as spaces):
  a WAITING word first (utility lock, minimum standstill, flushing: normal
  waits that say "EVU-Abschaltung" must not count as a fault), then a FAULT
  word, then a PROTECTION word, then a PAUSE word (a plain "Sperre";
  "Hochdrucksperre" is protection). Anything else is unclassified and shown,
  never counted.
- On with at least MIN_ENTRIES entries of protection messages in the window
  (own assumption: one is chance, a daily return is a pattern; a pump that
  reports a flow monitor once per cycle gets there within a day). Unknown
  (too_few_days) while fewer than WINDOW_DAYS days are observed and it is
  not on. No hysteresis: the rolling window is one.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from .health import TOO_FEW_DAYS, Finding

WINDOW_DAYS = 7
MIN_ENTRIES = 3  # own assumption, docs/GESUNDHEITSCHECK.md 4.13
MAX_TEXTS = 20  # different texts per day
MAX_LENGTH = 60
# A protection entry this long before the start of a defrost is part of
# the defrost (own assumption, docs/GESUNDHEITSCHECK.md 4.13).
BEFORE_DEFROST = timedelta(minutes=10)
OVERFLOW = "…"

PROTECTION = "protection"
FAULT = "fault"
WAITING = "waiting"
UNCLASSIFIED = "unclassified"

# Checked first: normal waits whose names may hold a protection word.
WAITING_WORDS = (
    # German
    "evu",
    "netzbelastung",
    "netzbetreiber",
    "sg ready",
    "smart grid",
    "schaltspielsperre",
    "mindeststandzeit",
    "mindestlaufzeit",
    "mindestpause",
    "einschaltverzögerung",
    "anlaufverzögerung",
    "spülen",
    "spülung",
    "primärpumpenvorlauf",
    "pumpenvorlauf",
    "pumpennachlauf",
    "nachlauf",
    "bereitschaft",
    "betriebsbereit",
    "standby",
    # English
    "utility",
    "demand response",
    "anti cycl",
    "minimum off",
    "minimum run",
    "min off",
    "start delay",
    "compressor delay",
    "pre run",
    "overrun",
    "purge",
    "flush",
    "ready",
)
# Faults: always counted (checked before the protection words).
FAULT_WORDS = (
    # German
    "störung",
    "alarm",
    "fehler",
    "notbetrieb",
    # English
    "error",
    "fault",
    "failure",
    "emergency",
)
# Protection functions: not counted while the compressor runs through them.
PROTECTION_WORDS = (
    # German
    "durchfluss",
    "niederdruck",
    "hochdruck",
    "druck",
    "frostschutz",
    "taupunkt",
    "einsatzgrenze",
    "sicherung",
    "abschaltung",
    # English
    "pressure",
    "flow switch",
    "flow monitor",
    "low flow",
    "no flow",
    "frost protection",
    "antifreeze",
    "dew point",
    "operating limit",
    "safety",
    "lockout",
)
# Checked last: a plain lock or pause.
PAUSE_WORDS = (
    "sperre",
    "gesperrt",
    "pause",
    "warte",
    "wait",
    "block",
    "lock",
    "delay",
)

_UMLAUTS = str.maketrans(
    {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "-": " ", "_": " "}
)


def _normal(text: str) -> str:
    return " ".join(text.casefold().translate(_UMLAUTS).split())


def _normals(words: Iterable[str]) -> tuple[str, ...]:
    return tuple(_normal(w) for w in words)


_WAITING = _normals(WAITING_WORDS)
_FAULT = _normals(FAULT_WORDS)
_PROTECTION = _normals(PROTECTION_WORDS)
_PAUSE = _normals(PAUSE_WORDS)


def kind(text: str) -> str:
    """FAULT, PROTECTION, WAITING or UNCLASSIFIED."""
    value = _normal(text)
    if any(w in value for w in _WAITING):
        return WAITING
    if any(w in value for w in _FAULT):
        return FAULT
    if any(w in value for w in _PROTECTION):
        return PROTECTION
    if any(w in value for w in _PAUSE):
        return WAITING
    return UNCLASSIFIED


@dataclass
class StatusCounter:
    """Entries of status texts per local day (ISO date -> text -> count)."""

    days: dict[str, dict[str, int]] = field(default_factory=dict)
    since: date | None = None  # counting since (first day observed)
    last: str | None = None  # last known text of the activity entity
    # Protection entries waiting for a defrost or their end (text ->
    # entered, day, compressor running since they were entered); memory
    # only, not saved.
    pending: dict[str, tuple[datetime, date, bool]] = field(
        default_factory=dict, compare=False
    )
    # The compressor now (None: unknown or not mapped); memory only.
    compressor: bool | None = field(default=None, compare=False)

    def observe(self, state: str | None, at: datetime, day: date, other: bool) -> bool:
        """A state of the activity entity at `at` (local `day`); `other`: it
        carries no mode.

        True when an entry was counted (to be saved). A new text alone
        waits for the next save of the live file (a stop saves it too)."""
        counted = self.settle(at)
        if state is None or state.strip() in ("", "unknown", "unavailable"):
            return counted
        text = state.strip()[:MAX_LENGTH]
        if text == self.last:
            return counted
        previous, self.last = self.last, text
        # A protection entry left while the compressor ran all along: normal.
        if (
            previous is not None
            and (waiting := self.pending.get(previous))
            and waiting[2]
        ):
            del self.pending[previous]
        if previous is None or not other:
            return counted
        if kind(text) == PROTECTION:
            if (earlier := self.pending.pop(text, None)) is not None:
                self._count(text, earlier[1])
                counted = True
            self.pending[text] = (at, day, self.compressor is True)
            return counted
        self._count(text, day)
        return True

    def compressor_state(self, on: bool | None) -> None:
        """The compressor's state now; a stop ends "running throughout" for
        every waiting protection entry. Unknown changes nothing."""
        if on is None:
            return
        self.compressor = on
        if not on:
            self.pending = {
                text: (entered, day, False)
                for text, (entered, day, _) in self.pending.items()
            }

    def defrost(self, at: datetime) -> tuple[bool, int]:
        """A defrost starts at `at`: the waiting protection entries entered
        at most BEFORE_DEFROST before are dropped, older ones counted.
        Returns (any counted, number dropped)."""
        counted = self.settle(at)
        dropped = len(self.pending)
        self.pending.clear()
        return counted, dropped

    def settle(self, now: datetime) -> bool:
        """Count the waiting entries without a defrost for BEFORE_DEFROST;
        True if any was counted."""
        if not self.pending:
            return False
        # Still running throughout: wait for the end of the status.
        due = [
            t
            for t, (entered, _, running) in self.pending.items()
            if now - entered > BEFORE_DEFROST and not running
        ]
        for text in due:
            self._count(text, self.pending.pop(text)[1])
        return bool(due)

    def _count(self, text: str, day: date) -> None:
        counts = self.days.setdefault(day.isoformat(), {})
        if text not in counts and len(counts) >= MAX_TEXTS:
            text = OVERFLOW
        counts[text] = counts.get(text, 0) + 1

    def prune(self, today: date) -> bool:
        """Drop the days before the window; True if any was dropped."""
        first = (today - timedelta(days=WINDOW_DAYS - 1)).isoformat()
        old = [d for d in self.days if d < first]
        for day in old:
            del self.days[day]
        return bool(old)

    def finding(self, today: date) -> Finding:
        return status_messages(self.days, today, self.since)

    def as_dict(self) -> dict[str, Any]:
        return {
            "days": self.days,
            "since": self.since.isoformat() if self.since else None,
            "last": self.last,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> StatusCounter:
        if not data:
            return cls()
        since = data.get("since")
        return cls(
            days={
                str(d): {str(t): int(n) for t, n in counts.items()}
                for d, counts in (data.get("days") or {}).items()
            },
            since=date.fromisoformat(since) if since else None,
            last=data.get("last"),
        )


def _sorted(counts: Mapping[str, int]) -> dict[str, int]:
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def status_messages(
    days: Mapping[str, Mapping[str, int]],
    today: date,
    since: date | None,
    *,
    threshold: int = MIN_ENTRIES,
    length: int = WINDOW_DAYS,
) -> Finding:
    """Entries of protection messages in the last `length` days (today
    included) against `threshold`."""
    first = (today - timedelta(days=length - 1)).isoformat()
    last = today.isoformat()
    total: dict[str, int] = {}
    for day, counts in days.items():
        if first <= day <= last:
            for text, count in counts.items():
                total[text] = total.get(text, 0) + count
    by_kind: dict[str, dict[str, int]] = {PROTECTION: {}, WAITING: {}, UNCLASSIFIED: {}}
    for text, count in total.items():
        found = UNCLASSIFIED if text == OVERFLOW else kind(text)
        # Faults count for the finding like protection entries.
        by_kind[PROTECTION if found == FAULT else found][text] = count
    protection = _sorted(by_kind[PROTECTION])
    entries = sum(protection.values())
    top = next(iter(protection.items()), (None, 0))
    observed = 0 if since is None else max(0, min(length, (today - since).days + 1))
    evidence: dict[str, Any] = {
        "entries_7d": entries,
        "most_frequent": top[0],
        "most_frequent_count": top[1],
        "protection": protection,
        "waiting": _sorted(by_kind[WAITING]),
        "unclassified": _sorted(by_kind[UNCLASSIFIED]),
        "days_observed": observed,
        "threshold_entries": threshold,
    }
    if entries >= threshold:
        return Finding(True, None, evidence)
    if observed < length:
        return Finding(None, TOO_FEW_DAYS, evidence)
    return Finding(False, None, evidence)
