"""Fail-direction table (D-17; Test T3.6): one test per row, F-1 to F-11.

F-9 was deleted in v0.2 (ledger C-01: the D-02 contingency path does not exist); its ID is not
reused. Every test checks the direction a failure takes: unavailable or uncertain, never zero
and never a quiet ``low``.
"""

from __future__ import annotations

import json
from pathlib import Path

from custom_components.dlabs_hygrisk.core import const as c
from custom_components.dlabs_hygrisk.core import freshness, psychro, state, vtt
from custom_components.dlabs_hygrisk.core.series import HourInputs, SpaceParams, advance_hour
from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

from .test_engine import ATTIC, BELOW, CRAWL, EXT, INT, hour, run

STRINGS = json.loads(
    (Path(__file__).resolve().parents[2] / "custom_components" / "dlabs_hygrisk" / "strings.json").read_text(
        encoding="utf-8"
    )
)
FLAG_TEXT = STRINGS["entity"]["binary_sensor"]["result_limited"]["state_attributes"]["flags"]["state"]


def test_f1_air_invalid_unavailable_never_zero() -> None:
    st_, res = run(INT, [hour(0, rh=97.0), hour(1, ti=None, stale_roles=frozenset({"air_t"}))])
    r = res[1]
    assert r.verdict.state == "unavailable" and r.index is None and r.index_room_air is None
    assert r.confidence == "none" and r.critical_ts is None
    assert r.data_problem.on and "input_stale" in r.data_problem.codes
    assert "fix_air_sensor" in r.advice
    assert st_.get_series("L").m == res[0].index  # paused, not zeroed


def test_f2_outdoor_missing_exterior_room_uncertain() -> None:
    _, res = run(EXT, [hour(0, to=None, invalid_roles=frozenset({"outdoor_t"}))])
    r = res[0]
    assert r.verdict.state == "uncertain" and r.m_e is None and r.c_status == "unavailable"
    assert r.index_series == "room_air" and r.index is not None  # mold_index shows L
    assert "NO_OUTDOOR_SOURCE" in r.flags and r.result_limited.on
    assert r.condensation is None and r.condensation_possible is None and r.surface_ts is None
    assert "fix_outdoor_source" in r.advice


def test_f2_outdoor_missing_with_room_air_watch_gives_at_least() -> None:
    st_ = state.CoreSpaceState()
    s = vtt.SeriesState(m=1.5)
    st_.put_series("L", s)
    _, res = run(EXT, [hour(0, rh=40.0)], st_)
    assert (res[0].verdict.state, res[0].verdict.qualifier) == ("watch", "at_least")


def test_f3_outdoor_not_colder_e_equals_l() -> None:
    _, res = run(EXT, [hour(0, to=25.0)])
    r = res[0]
    assert r.surface_method == "room_air" and r.surface_ts == 20.0
    assert {"OUTDOOR_NOT_COLDER", "HIDDEN_INTERFACE_COOLED_WALL"} <= r.flags
    assert r.collapsed and r.m_c is None
    assert r.confidence == "low"


def test_f4_tg_missing_ground_coupled_never_low() -> None:
    _, res = run(BELOW, [hour(h, rh=40.0, to=5.0) for h in range(30)])
    r = res[-1]
    assert r.c_status == "unavailable" and r.index_cautious is None
    assert r.verdict.state == "uncertain"
    assert "GROUND_REF_MISSING" in r.flags and "add_ground_reference" in r.advice


def test_f5_probe_stale_falls_back_with_flag() -> None:
    _, res = run(
        CRAWL,
        [hour(0, probe_ts=18.0, to=10.0, tg=12.0), hour(1, to=10.0, tg=12.0, stale_roles=frozenset({"probe"}))],
    )
    assert res[0].surface_method == "measured" and res[0].confidence in ("medium", "low")
    r = res[1]
    assert r.surface_method == "bounded" and "INPUT_STALE" in r.flags and "fix_probe" in r.advice
    assert r.condensation is None  # no best estimate in a probe-only space (SO-5)


def test_f6_gap_pauses_every_series() -> None:
    st_, _ = run(CRAWL, [hour(0, rh=95.0, to=10.0, tg=12.0)])
    before = {k: st_.get_series(k) for k in "LEC"}
    advance_hour(st_, hour(1, ti=None), CRAWL)
    for k in "LEC":
        after = st_.get_series(k)
        assert (after.m, after.tau) == (before[k].m, before[k].tau)


def test_f7_rh_above_80_flag_only() -> None:
    _, res = run(INT, [hour(0, rh=85.0)])
    r = res[0]
    assert "SENSOR_RANGE" in r.flags and not r.data_problem.on and not r.result_limited.on


def test_f8_surface_above_50_held() -> None:
    _, res = run(ATTIC, [hour(0, ti=55.0, rh=10.0, to=30.0)])
    r = res[0]
    assert r.outcomes["L"] is vtt.StepOutcome.HELD_HOT and "OUT_OF_RANGE_HOT" in r.flags
    assert not r.data_problem.on


def test_f11_air_outside_magnus_is_valid_held_hour() -> None:
    inp = HourInputs(hour=0, air_valid=True, ti=65.0, e=None, to=30.0)
    _, res = run(ATTIC, [inp])
    r = res[0]
    assert r.verdict.state != "unavailable" and "OUT_OF_RANGE_AIR" in r.flags
    assert r.critical_ts.reason.value == "out_of_range" and r.dew_point is None


def test_f2_ground_coupled_partial_c_advances_but_is_not_passed() -> None:
    """Outdoor missing with T_g present: C partial still steps and drives risk_possible
    (partial: true), but the verdict gets M_C None (V24)."""
    st_ = state.CoreSpaceState()
    st_.put_series("C", vtt.SeriesState(m=2.5))
    _, res = run(BELOW, [hour(0, ti=20.0, rh=95.0, tg=8.0, invalid_roles=frozenset({"outdoor_t"}))], st_)
    r = res[0]
    assert r.c_status == "partial" and r.partial and r.m_c is None
    assert r.index_cautious is not None and r.index_cautious != 2.5  # series C advanced
    assert r.risk_possible is True  # band(M_C) elevated
    assert r.verdict.state != "low" and "NO_OUTDOOR_SOURCE" in r.flags


def test_f3_flag_text_and_never_in_ground_coupled_room() -> None:
    text = FLAG_TEXT["outdoor_not_colder"]
    assert "air conditioning" in text and "ground" in text
    slab_yes = SpaceParams(SpaceConfig("room", "slab", "yes"), vtt.SENSITIVE, outdoor_configured=True)
    _, res = run(slab_yes, [hour(0, to=25.0, tg=12.0)])
    r = res[0]
    assert "OUTDOOR_NOT_COLDER" not in r.flags and r.m_e is None and r.surface_method != "room_air"


def test_f7_sensor_range_never_changes_the_index() -> None:
    _, res = run(INT, [hour(0, rh=85.0)])
    s = vtt.SeriesState()
    vtt.step_from_e(s, 20.0, psychro.vapor_pressure(20.0, 85.0), vtt.SENSITIVE, c.K3_DEFAULT.value)
    assert res[0].index == s.m and res[0].index_room_air == s.m


def test_f8_held_hour_counts_as_covered_and_keeps_timer() -> None:
    st_ = state.CoreSpaceState()
    st_.put_series("L", vtt.SeriesState(m=1.2, tau=7))
    run(ATTIC, [hour(0, ti=55.0, rh=10.0, to=30.0)], st_)
    after = st_.get_series("L")
    assert (after.m, after.tau) == (1.2, 7)
    assert st_.gap_log["coverage_pct"] == 100


def test_f10_surface_at_or_below_zero_declines_only() -> None:
    for ts in (0.0, -1.0, -50.0):  # including exactly 0 and below the Magnus range
        s = vtt.SeriesState(m=2.0, tau=0)
        out = vtt.step_from_e(s, ts, psychro.vapor_pressure(5.0, 90.0), vtt.SENSITIVE, c.K3_DEFAULT.value)
        assert out is vtt.StepOutcome.DECLINE and s.m < 2.0
    _, res = run(INT, [hour(0, ti=-5.0, rh=90.0)])
    assert "BELOW_FREEZING" in res[0].flags and res[0].outcomes["L"] is vtt.StepOutcome.DECLINE


def test_f11_range_handling() -> None:
    # Ts > 60 °C is a held hour, not invalid.
    s = vtt.SeriesState(m=1.0)
    assert vtt.step_from_e(s, 65.0, 50.0, vtt.SENSITIVE, c.K3_DEFAULT.value) is vtt.StepOutcome.HELD_HOT
    # Air valid but below the Magnus range: e = None, L declines because Ti <= 0.
    st_ = state.CoreSpaceState()
    st_.put_series("L", vtt.SeriesState(m=1.0))
    _, res = run(INT, [HourInputs(hour=0, air_valid=True, ti=-50.0, e=None)], st_)
    r = res[0]
    assert r.outcomes["L"] is vtt.StepOutcome.DECLINE and "OUT_OF_RANGE_AIR" in r.flags
    assert r.dew_point is None and r.surface_rhs is None and not r.data_problem.on
    # Outdoor T at any plausible value is used as is (no Magnus check on To).
    _, res = run(EXT, [hour(0, to=-60.0)])
    assert res[0].surface_method == "design"
    # Outside the plausibility range: INPUT_INVALID (the glue passes None), never zero.
    assert freshness.plausible(95.0, freshness.Role.AIR_T) is None
    assert freshness.plausible(-95.0, freshness.Role.OUTDOOR_T) is None
    assert freshness.plausible(101.0, freshness.Role.RH) is None
