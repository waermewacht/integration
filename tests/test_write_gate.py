"""When an entity writes: at once for anything new, counter attributes alone
at most every quarter of an hour, nothing when nothing changed."""

from custom_components.waermewacht.write_gate import (
    ATTRIBUTE_INTERVAL_SECONDS,
    WriteGate,
    shown,
)

STATE = (True, "3.11", None, None)


def ratio(heat: float, **more: object) -> dict:
    return {"heat_kwh": heat, "electricity_kwh": heat / 3, "period_start": "x", **more}


def test_first_write_is_due() -> None:
    assert WriteGate().due(shown(STATE, ratio(10.0)), 0.0)


def test_counter_attributes_alone_wait_a_quarter_of_an_hour() -> None:
    gate = WriteGate()
    assert gate.due(shown(STATE, ratio(10.0)), 0.0)
    # Every minute a little more heat: written once per quarter of an hour.
    written = [
        minute
        for minute in range(1, 61)
        if gate.due(shown(STATE, ratio(10.0 + minute / 100)), minute * 60.0)
    ]
    assert written == [15, 30, 45, 60]


def test_new_state_is_written_at_once() -> None:
    gate = WriteGate()
    assert gate.due(shown(STATE, ratio(10.0)), 0.0)
    assert not gate.due(shown(STATE, ratio(10.1)), 60.0)
    assert gate.due(shown((True, "3.12", None, None), ratio(10.2)), 120.0)
    # The interval counts from that write.
    assert not gate.due(shown((True, "3.12", None, None), ratio(10.3)), 180.0)


def test_other_attributes_are_written_at_once() -> None:
    gate = WriteGate()
    assert gate.due(shown(STATE, ratio(10.0)), 0.0)
    assert gate.due(shown(STATE, ratio(10.1, period_start="y")), 60.0)
    assert gate.due(
        shown(STATE, ratio(10.1, period_start="y", reason="no_price")), 120.0
    )


def test_a_counter_attribute_that_comes_or_goes_is_written_at_once() -> None:
    gate = WriteGate()
    assert gate.due(shown(STATE, {"period_start": "x"}), 0.0)
    assert gate.due(shown(STATE, ratio(10.0)), 60.0)
    assert gate.due(shown(STATE, {"period_start": "x"}), 120.0)


def test_own_counter_attributes() -> None:
    """Another integration names its own counter attributes."""
    gate = WriteGate()
    counters = frozenset({"ranking"})
    assert gate.due(shown(STATE, {"ranking": [1.0]}, counters), 0.0)
    assert not gate.due(shown(STATE, {"ranking": [1.1]}, counters), 60.0)
    # heat_kwh is not a counter attribute there: written at once.
    assert gate.due(shown(STATE, {"ranking": [1.1], "heat_kwh": 1}, counters), 120.0)


def test_availability_and_last_reset_are_written_at_once() -> None:
    gate = WriteGate()
    assert gate.due(shown(STATE, None), 0.0)
    assert gate.due(shown((False, "3.11", None, None), None), 60.0)
    assert gate.due(shown((False, "3.11", "2026-12-03", None), None), 120.0)


def test_nothing_changed_writes_nothing() -> None:
    gate = WriteGate()
    assert gate.due(shown(STATE, ratio(10.0)), 0.0)
    assert not gate.due(shown(STATE, ratio(10.0)), ATTRIBUTE_INTERVAL_SECONDS * 4)


def test_waiting_counters_are_written_after_the_interval() -> None:
    """A counter change that waited is written later, even without a new one."""
    gate = WriteGate()
    assert gate.due(shown(STATE, ratio(10.0)), 0.0)
    assert not gate.due(shown(STATE, ratio(10.5)), 60.0)
    assert gate.due(shown(STATE, ratio(10.5)), ATTRIBUTE_INTERVAL_SECONDS + 60.0)
    assert not gate.due(shown(STATE, ratio(10.5)), ATTRIBUTE_INTERVAL_SECONDS * 3)
