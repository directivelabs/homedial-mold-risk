"""Unit, input and range properties (Test T3.1; canonical §E; D-08).

The product converts every temperature input with Home Assistant's TemperatureConverter
in the glue [R8a-05]; the core only sees °C. These tests use a test-only converter with
the same definitions to show that a series fed in °C, °F, K or a random mix gives the
same M after conversion (P-U1).
"""

from __future__ import annotations

import inspect
import math

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from custom_components.dlabs_hygrisk.core import const, freshness, psychro, vtt
from custom_components.dlabs_hygrisk.core.freshness import Role


def to_celsius(value: float, unit: str) -> float:
    """Test-only stand-in for TemperatureConverter.convert(value, unit, °C)."""
    if unit == "°C":
        return value
    if unit == "°F":
        return (value - 32.0) / 1.8
    if unit == "K":
        return value - 273.15
    raise ValueError(unit)


def from_celsius(value: float, unit: str) -> float:
    if unit == "°C":
        return value
    if unit == "°F":
        return value * 1.8 + 32.0
    if unit == "K":
        return value + 273.15
    raise ValueError(unit)


UNITS = st.sampled_from(["°C", "°F", "K"])
HOUR = st.tuples(
    st.floats(min_value=-30.0, max_value=45.0),  # air T, °C
    st.floats(min_value=1.0, max_value=100.0),  # air RH, %
    st.floats(min_value=-30.0, max_value=45.0),  # surface T, °C
    UNITS,
    UNITS,
)


def _run(hours, convert: bool) -> vtt.SeriesState:
    s = vtt.SeriesState()
    for t_air, rh_air, ts, unit_air, unit_ts in hours:
        if convert:
            t_air = to_celsius(from_celsius(t_air, unit_air), unit_air)
            ts = to_celsius(from_celsius(ts, unit_ts), unit_ts)
        e = psychro.vapor_pressure(t_air, rh_air)
        vtt.step_from_e(s, ts, e, vtt.SENSITIVE, const.K3_DEFAULT.value)
    return s


def _near_edge(hours) -> bool:
    for t_air, rh_air, ts, _, _ in hours:
        if abs(ts) < 1e-9 or abs(ts - 20.0) < 1e-9:
            return True
        if ts > 0:
            rhs, _ = psychro.surface_rh(psychro.vapor_pressure(t_air, rh_air), ts)
            if abs(rhs - vtt.rh_crit(ts, vtt.SENSITIVE)) < 1e-9:
                return True
    return False


@given(st.lists(HOUR, min_size=1, max_size=48))
def test_p_u1_unit_identity(hours) -> None:
    """Same physical series in °C, °F, K or a mix → same M (≤ 1e-9) and same Ts (≤ 1e-9 rel)."""
    assume(not _near_edge(hours))
    a, b = _run(hours, convert=False), _run(hours, convert=True)
    assert abs(a.m - b.m) <= 1e-9
    assert a.tau == b.tau
    for t_air, _, ts, unit_air, unit_ts in hours:
        for t, u in ((t_air, unit_air), (ts, unit_ts)):
            back = to_celsius(from_celsius(t, u), u)
            assert abs(back - t) <= 1e-9 * max(1.0, abs(t))


@pytest.mark.parametrize(
    ("value", "role"),
    [
        (float("nan"), Role.AIR_T),
        (float("inf"), Role.AIR_T),
        (float("-inf"), Role.PROBE_T),
        ("21.5", Role.AIR_T),
        (None, Role.AIR_T),
        (True, Role.RH),
        (-0.1, Role.RH),
        (100.1, Role.RH),
        (90.5, Role.AIR_T),
        (-90.5, Role.AIR_T),
        (60.5, Role.OUTDOOR_T),
        (100.5, Role.PROBE_T),
    ],
)
def test_p_u3_bad_values_become_none(value, role) -> None:
    assert freshness.plausible(value, role) is None


@pytest.mark.parametrize(
    ("value", "role"),
    [(0.0, Role.AIR_T), (0, Role.OUTDOOR_T), (-90.0, Role.AIR_T), (90.0, Role.AIR_T), (0.0, Role.RH), (100.0, Role.RH)],
)
def test_p_u4_zero_and_range_ends_are_values(value, role) -> None:
    got = freshness.plausible(value, role)
    assert got is not None
    assert got == value


def test_p_u3_out_of_magnus_but_plausible_is_not_invalid() -> None:
    """Air at 65 °C is plausible (≤ 90 °C) but outside Magnus: valid, e = None (§E)."""
    assert freshness.plausible(65.0, Role.AIR_T) == 65.0
    assert psychro.vapor_pressure(65.0, 20.0) is None
    assert psychro.vapor_pressure(-50.0, 20.0) is None
    assert psychro.vapor_pressure(20.0, 101.0) is None
    assert psychro.vapor_pressure(20.0, float("nan")) is None


def test_p_u4_zero_degrees_is_a_decline_hour_not_a_gap() -> None:
    s = vtt.SeriesState(m=1.0)
    assert vtt.step_surface(s, 0.0, 100.0, vtt.VERY_SENSITIVE, 0.1) is vtt.StepOutcome.DECLINE
    assert s.valid_hours == 1
    assert psychro.vapor_pressure(0.0, 50.0) == 0.5 * 6.112


def test_p_u5_no_truncation() -> None:
    e = psychro.vapor_pressure(23.0, 55.0)
    rhs, _ = psychro.surface_rh(e, 18.0)
    assert isinstance(rhs, float) and rhs != int(rhs)
    assert abs(rhs - round(rhs, 2)) > 0.0


def test_p_u6_no_pressure_or_altitude_input() -> None:
    banned = ("pressure_pa", "pressure", "altitude", "elevation", "humidity_ratio", "enthalpy")
    for mod in (psychro, vtt, freshness):
        for name, fn in inspect.getmembers(mod, inspect.isfunction):
            if fn.__module__ != mod.__name__:
                continue
            for p in inspect.signature(fn).parameters:
                assert p not in banned, f"{mod.__name__}.{name}({p})"
            assert not any(b in name for b in ("humidity_ratio", "enthalpy"))


@given(
    st.floats(min_value=-90.0, max_value=100.0),
    st.one_of(st.none(), st.floats(min_value=0.1, max_value=80.0)),
    st.sampled_from(sorted(vtt.CLASSES)),
    st.booleans(),
)
def test_p_u7_magnus_range_only_on_e_w_arguments(ts, e, cls_key, air_valid) -> None:
    """e_w() is never called outside -45..+60 °C; Ts ≤ 0 never calls e_w or ln."""
    calls: list[float] = []
    real = psychro.e_w

    def spy(t):
        calls.append(t)
        return real(t)

    real_log_f = vtt.log_f_growth

    def log_f_spy(ts_c, rhs, w):
        assert ts_c > 0
        return real_log_f(ts_c, rhs, w)

    mp = pytest.MonkeyPatch()
    mp.setattr(psychro, "e_w", spy)
    mp.setattr(vtt, "log_f_growth", log_f_spy)
    try:
        vtt.step_from_e(vtt.SeriesState(m=1.0), ts, e, vtt.CLASSES[cls_key], 0.1, air_valid=air_valid)
    finally:
        mp.undo()
    assert all(-45.0 <= t <= 60.0 for t in calls)
    if ts <= 0:
        assert calls == []


def test_e_w_refuses_outside_magnus_range() -> None:
    for t in (-45.0001, 60.0001, float("nan")):
        with pytest.raises(psychro.MagnusRangeError):
            psychro.e_w(t)
    assert psychro.e_w(-45.0) > 0 and psychro.e_w(60.0) > 0


def test_p4_dew_point_none_cases() -> None:
    """P4: e ≤ 0 → None; Td outside the Magnus range → None (no -50 convention)."""
    assert psychro.dew_point(0.0) is None
    assert psychro.dew_point(-1.0) is None
    assert psychro.dew_point(float("nan")) is None
    assert psychro.dew_point(psychro.e_w(-45.0) * 0.5) is None
    assert psychro.dew_point_raw(psychro.e_w(-45.0) * 0.5) < -45.0


def test_p_m1_surface_rh_falls_as_surface_warms() -> None:
    """P-M1: at fixed vapor pressure, RHs falls strictly as Ts rises (below the clamp)."""
    e = psychro.vapor_pressure(30.0, 40.0)
    prev = math.inf
    for i in range(0, 600):
        ts = 15.0 + i * 0.05
        rhs, cond = psychro.surface_rh(e, ts)
        if not cond:
            assert rhs < prev
            prev = rhs


def test_surface_rh_clamp_at_dew_point() -> None:
    e = psychro.vapor_pressure(20.0, 50.0)
    td = psychro.dew_point(e)
    assert psychro.surface_rh(e, td - 0.01) == (100.0, True)
    rhs, cond = psychro.surface_rh(e, td + 0.01)
    assert rhs < 100.0 and not cond
