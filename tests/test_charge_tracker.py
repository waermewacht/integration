"""Charges from the activity: start, defrost, late energy, gaps; and the
backup heater check on normal charges."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.waermewacht.charges import (
    COARSE_LATE,
    LATE,
    Charge,
    ChargeTracker,
    disinfection_split,
    late_window,
)
from custom_components.waermewacht.energy import Kind
from custom_components.waermewacht.health import TOO_FEW_CHARGES, aux_dhw_charges
from custom_components.waermewacht.model import Activity

T0 = datetime(2026, 1, 15, 6, 0, tzinfo=UTC)


def at(minutes: float) -> datetime:
    return T0 + timedelta(minutes=minutes)


def test_charge_with_defrost_and_late_energy() -> None:
    tracker = ChargeTracker()
    assert tracker.set_activity(Activity.HEATING, at(0), 42.0) is None
    tracker.add(Kind.HEAT, 1.0, at(1))  # no charge: not counted
    tracker.set_activity(Activity.DHW, at(10), 42.0)
    tracker.temperature(47.5)
    tracker.add(Kind.HEAT, 2.0, at(20))
    tracker.add(Kind.ELEC, 0.6, at(20))
    tracker.set_activity(Activity.DEFROST, at(25), None)  # does not end it
    tracker.set_activity(Activity.DHW, at(28), None)
    tracker.temperature(52.0)
    tracker.set_activity(Activity.HEATING, at(40), 41.0)
    tracker.add(Kind.HEAT, 0.5, at(42))  # the counter reports late
    tracker.add(Kind.AUX, 0.1, at(42))
    assert tracker.tick(at(44)) is None
    tracker.add(Kind.HEAT, 9.9, at(46))  # too late
    done = tracker.tick(at(46))
    assert done is not None
    assert (done.start, done.end) == (at(10), at(40))
    assert done.heat_kwh == pytest.approx(2.5)
    assert done.electricity_kwh == pytest.approx(0.6)
    assert done.aux_kwh == pytest.approx(0.1)
    assert (done.start_dhw_temp, done.max_dhw_temp) == (42.0, 52.0)
    assert done.lift == pytest.approx(10.0)
    assert not done.uncertain
    assert tracker.tick(at(50)) is None


def test_next_charge_hands_out_the_closing_one() -> None:
    tracker = ChargeTracker()
    tracker.set_activity(Activity.DHW, at(0), None)
    tracker.set_activity(Activity.OFF, at(10), None)
    done = tracker.set_activity(Activity.DHW, at(12), None)
    assert done is not None and done.end == at(10)
    assert tracker.open is not None and tracker.closing is None


def test_unknown_activity_and_restart_leave_a_gap() -> None:
    tracker = ChargeTracker()
    tracker.set_activity(Activity.DHW, at(0), None)
    tracker.set_activity(None, at(5), None)
    assert tracker.open is not None and tracker.open.uncertain

    other = ChargeTracker()
    other.set_activity(Activity.DHW, at(0), 40.0)
    data = other.as_dict()
    restored = ChargeTracker()
    restored.restore(data, saved_at=at(1), now=at(1) + LATE / 2)
    assert restored.open is not None and not restored.open.uncertain
    restored = ChargeTracker()
    restored.restore(data, saved_at=at(1), now=at(1) + 2 * LATE)
    assert restored.open is not None and restored.open.uncertain


def normal(start: float, aux: float, top: float = 50.0) -> Charge:
    return Charge(
        start=at(start),
        end=at(start + 30),
        heat_kwh=3.0,
        electricity_kwh=1.0,
        aux_kwh=aux,
        max_dhw_temp=top,
        start_dhw_temp=40.0,
    )


def test_backup_heater_in_normal_charges() -> None:
    disinfection = normal(0, 2.0, top=62.0)  # may use the heater
    charges = [disinfection] + [normal(60 * i, 0.0) for i in range(1, 11)]
    split = disinfection_split(charges, at(0), at(24 * 60))
    result = aux_dhw_charges(split)
    assert result.problem is False
    assert result.evidence["disinfections"] == 1
    assert result.evidence["aux_kwh_disinfections"] == 2.0

    charges = [normal(60 * i, 0.2) for i in range(10)]  # 0.2 of 1.2 kWh
    result = aux_dhw_charges(disinfection_split(charges, at(0), at(24 * 60)))
    assert result.problem is True
    assert result.evidence["aux_share"] == pytest.approx(16.7)

    result = aux_dhw_charges(disinfection_split(charges[:9], at(0), at(24 * 60)))
    assert result.problem is None and result.reason == TOO_FEW_CHARGES


def test_whole_kwh_electricity_arrives_late() -> None:
    """Daikin over P1P2MQTT: the kWh of electricity came 27 minutes after the
    charge ended. With whole kWh the charge waits up to COARSE_LATE, unless
    the next charge starts first."""
    tracker = ChargeTracker()
    tracker.late = COARSE_LATE
    tracker.set_activity(Activity.DHW, at(0), 41.0)
    tracker.add(Kind.HEAT, 3.0, at(20))
    tracker.set_activity(Activity.HEATING, at(30), 45.0)
    tracker.add(Kind.HEAT, 1.0, at(32))
    assert tracker.tick(at(40)) is None  # still waiting
    tracker.add(Kind.ELEC, 1.0, at(57))
    done = tracker.tick(at(30) + COARSE_LATE)
    assert done is not None
    assert (done.heat_kwh, done.electricity_kwh) == (4.0, 1.0)

    # The next charge ends the wait early; its energy is its own.
    tracker.set_activity(Activity.DHW, at(300), 40.0)
    tracker.set_activity(Activity.HEATING, at(320), 45.0)
    done = tracker.set_activity(Activity.DHW, at(340), 44.0)
    assert done is not None and done.end == at(320)
    tracker.add(Kind.ELEC, 1.0, at(345))
    assert done.electricity_kwh == 0
    assert LATE < COARSE_LATE


def test_sparse_counters_take_late_energy_longer() -> None:
    """Luxtronik: the energy input in 0.01 kWh comes only every two hours,
    up to 1.5 h after the heat of a charge (pattern of a real history,
    values made up). A counter that usually rises only every 10 minutes or
    less often while running gets COARSE_LATE as whole kWh do; one stall
    is no habit."""
    assert late_window(False, []) == LATE
    assert late_window(False, [[], [25.0, 30.0, 28.0], [300.0] * 5]) == LATE
    assert late_window(False, [[900.0, 2280.0, 1800.0]]) == COARSE_LATE  # Luxtronik
    assert late_window(False, [[1260.0], [25.0] * 5]) == LATE  # one stall
    assert late_window(False, [[30.0, 1200.0, 25.0]]) == LATE  # median
    assert late_window(True, [[]]) == COARSE_LATE  # whole kWh

    tracker = ChargeTracker()
    tracker.late = late_window(False, [[900.0, 2280.0, 1800.0]])
    tracker.set_activity(Activity.DHW, at(0), 45.0)  # 16:14
    tracker.add(Kind.HEAT, 0.8, at(15))
    tracker.add(Kind.ELEC, 0.59, at(37))  # 16:51
    tracker.add(Kind.HEAT, 2.7, at(75))
    tracker.set_activity(Activity.HEATING, at(76), 52.0)  # 17:30
    tracker.add(Kind.ELEC, 0.66, at(157))  # 18:51
    done = tracker.tick(at(76) + COARSE_LATE)
    assert done is not None
    assert done.heat_kwh == pytest.approx(3.5)
    assert done.electricity_kwh == pytest.approx(1.25)


def test_backup_heater_during_a_defrost_is_kept_apart() -> None:
    """A defrost in the middle of a charge with the heater only during the
    defrost (pattern of a real charge, values made up)."""
    tracker = ChargeTracker()
    tracker.set_activity(Activity.DHW, at(0), 41.0)
    tracker.add(Kind.HEAT, 1.5, at(10))
    tracker.add(Kind.ELEC, 0.5, at(10))
    tracker.set_activity(Activity.DEFROST, at(30), None)
    tracker.add(Kind.AUX, 0.2, at(32), defrost=True)
    tracker.add(Kind.AUX, 0.2, at(36), defrost=True)
    tracker.set_activity(Activity.DHW, at(38), None)
    tracker.add(Kind.AUX, 0.05, at(38), defrost=True)  # same second, late
    tracker.add(Kind.HEAT, 1.0, at(50))
    tracker.add(Kind.ELEC, 0.3, at(50))
    tracker.set_activity(Activity.OFF, at(60), None)
    done = tracker.tick(at(66))
    assert done is not None
    assert done.aux_kwh == 0.0
    assert done.aux_defrost_kwh == pytest.approx(0.45)
    # The defrost still costs the charge (boundary H3).
    assert done.input_kwh == pytest.approx(1.25)
    assert Charge.from_dict(done.as_dict()) == done

    split = disinfection_split([done], at(0), at(24 * 60))
    assert split.normal.aux_share == 0.0
    assert split.normal.ratio == pytest.approx(2.5 / 1.25)
    assert split.normal.input_kwh == pytest.approx(1.25)
    assert split.normal.defrost_aux_charges == 1
    result = aux_dhw_charges(split)
    assert result.evidence["aux_kwh"] == 0.0
    assert result.evidence["aux_kwh_defrost"] == 0.45
    assert result.evidence["defrost_aux_charges"] == 1


def test_stored_charge_without_defrost_heater() -> None:
    """Charges stored before the split load with no defrost heater."""
    data = Charge(start=at(0), end=at(30), aux_kwh=0.3).as_dict()
    del data["aux_defrost_kwh"]
    charge = Charge.from_dict(data)
    assert (charge.aux_kwh, charge.aux_defrost_kwh) == (0.3, 0.0)


def test_heater_shares_with_and_without_defrost() -> None:
    """The share is the heater outside defrosts in % of all charge
    electricity; ten charges each with 0.1 kWh in a defrost and 0.1 kWh
    outside stay below the limit, without the split they would not."""
    charges = []
    for i in range(10):
        charge = normal(60 * i, 0.1)
        charge.aux_defrost_kwh = 0.1
        charges.append(charge)
    result = aux_dhw_charges(disinfection_split(charges, at(0), at(24 * 60)))
    assert result.evidence["aux_share"] == pytest.approx(100 * 0.1 / 1.2, abs=0.05)
    assert result.problem is False
    assert result.evidence["aux_kwh_defrost"] == 1.0
