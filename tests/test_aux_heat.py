"""Backup heater behind the heat meter (issue #25, option add_aux_heat): its
electricity counts as heat too, booked last so it never decides standby,
defrosts or the split of common meters."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.waermewacht.backfill import (
    by_hour,
    energy_between,
    hour_totals,
)
from custom_components.waermewacht.energy import Kind, mode_ratio
from custom_components.waermewacht.model import Mode, Signal

H0 = datetime(2026, 1, 15, 0, tzinfo=UTC)
HEAT_DHW_MODES = (Mode.HEATING, Mode.DHW)


def test_without_the_option_the_heater_has_no_heat() -> None:
    changes = {Signal.HEAT_DHW: 2.0, Signal.ELEC_DHW: 0.6, Signal.AUX_DHW: 0.4}
    totals = hour_totals(changes, HEAT_DHW_MODES)
    assert totals.get(Kind.HEAT, Mode.DHW) == pytest.approx(2.0)
    assert totals.electricity(Mode.DHW) == pytest.approx(1.0)


def test_the_heater_electricity_counts_as_heat() -> None:
    changes = {Signal.HEAT_DHW: 2.0, Signal.ELEC_DHW: 0.6, Signal.AUX_DHW: 0.4}
    totals = hour_totals(changes, HEAT_DHW_MODES, aux_heat=True)
    assert totals.get(Kind.HEAT, Mode.DHW) == pytest.approx(2.4)
    assert totals.get(Kind.AUX, Mode.DHW) == pytest.approx(0.4)
    assert totals.electricity(Mode.DHW) == pytest.approx(1.0)
    assert mode_ratio(totals, Mode.DHW, 0.5) == pytest.approx(2.4)


def test_the_heater_alone_does_not_make_standby_running() -> None:
    """An hour with only the heater (a disinfection without compressor):
    the compressor meter's electricity stays standby, the heater has its
    own heat, AZ 1 for that hour."""
    changes = {Signal.HEAT_DHW: 0.0, Signal.ELEC_DHW: 0.02, Signal.AUX_DHW: 1.5}
    totals = hour_totals(changes, HEAT_DHW_MODES, aux_heat=True)
    assert totals.get(Kind.STANDBY, Mode.DHW) == pytest.approx(0.02)
    assert totals.get(Kind.ELEC, Mode.DHW) == 0.0
    assert totals.get(Kind.HEAT, Mode.DHW) == pytest.approx(1.5)


def test_common_meters_split_without_the_heater() -> None:
    """Ralf's setup: one heat meter and one compressor meter for heating and
    hot water, the heater apart. The heater's heat goes to hot water and
    does not change how the common meters are split."""
    changes = {
        Signal.HEAT_TOTAL: 3.0,
        Signal.ELEC_TOTAL: 1.0,
        Signal.AUX_DHW: 0.5,
    }
    shares = {
        Signal.HEAT_TOTAL: {Mode.HEATING: 1.0, Mode.DHW: 2.0},
        Signal.ELEC_TOTAL: {Mode.HEATING: 0.3, Mode.DHW: 0.7},
    }
    plain = hour_totals(changes, HEAT_DHW_MODES, shares=shares)
    added = hour_totals(changes, HEAT_DHW_MODES, shares=shares, aux_heat=True)
    assert added.get(Kind.HEAT, Mode.HEATING) == pytest.approx(1.0)
    assert added.get(Kind.HEAT, Mode.DHW) == pytest.approx(2.5)
    for mode in HEAT_DHW_MODES:
        assert added.get(Kind.ELEC, mode) == pytest.approx(plain.get(Kind.ELEC, mode))


def test_one_heater_for_all_modes() -> None:
    changes = {
        Signal.HEAT_HEATING: 0.5,
        Signal.ELEC_HEATING: 0.2,
        Signal.HEAT_DHW: 2.0,
        Signal.ELEC_DHW: 0.6,
        Signal.AUX_TOTAL: 0.3,
    }
    totals = hour_totals(changes, HEAT_DHW_MODES, aux_heat=True)
    # To the mode with the most heat, its heat too.
    assert totals.get(Kind.AUX, Mode.DHW) == pytest.approx(0.3)
    assert totals.get(Kind.HEAT, Mode.DHW) == pytest.approx(2.3)
    assert totals.get(Kind.HEAT, Mode.HEATING) == pytest.approx(0.5)


def test_look_back_takes_the_option() -> None:
    hourly = {
        Signal.HEAT_DHW: {H0: 2.0, H0 + timedelta(hours=1): 0.0},
        Signal.ELEC_DHW: {H0: 0.6, H0 + timedelta(hours=1): 0.0},
        Signal.AUX_DHW: {H0: 0.0, H0 + timedelta(hours=1): 1.0},
    }
    hours = by_hour(hourly, HEAT_DHW_MODES, aux_heat=True)
    assert hours[H0 + timedelta(hours=1)].get(Kind.HEAT, Mode.DHW) == pytest.approx(1.0)
    end = H0 + timedelta(hours=2)
    plain = energy_between(hourly, None, end, HEAT_DHW_MODES)
    added = energy_between(hourly, None, end, HEAT_DHW_MODES, aux_heat=True)
    assert plain.get(Kind.HEAT, Mode.DHW) == pytest.approx(2.0)
    assert added.get(Kind.HEAT, Mode.DHW) == pytest.approx(3.0)
