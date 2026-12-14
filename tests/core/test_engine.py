"""Hour engine tests: verdict guarantees (CLAUDE.md §2.10),
gap pause (P-S6), clock jump (P-T3), hemisphere shift (P-T1), restart round trip (P-T4),
never-zero (P-S3), and the surface-entity rules of canonical §L.
"""

from __future__ import annotations

import math
import random

from hypothesis import given, settings
from hypothesis import strategies as st

from custom_components.dlabs_hygrisk.core import psychro, state, surface, vtt
from custom_components.dlabs_hygrisk.core.series import HourInputs, SpaceParams, advance_hour
from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

VS, S = vtt.VERY_SENSITIVE, vtt.SENSITIVE
EXT = SpaceParams(SpaceConfig("room", "none", "yes"), S, design_f=0.70, outdoor_configured=True)
INT = SpaceParams(SpaceConfig("room", "none", "no"), S)
CRAWL = SpaceParams(SpaceConfig("crawl_space"), VS, crawl_type="vented", outdoor_configured=True, probe_configured=True)
ATTIC = SpaceParams(SpaceConfig("attic"), VS, outdoor_configured=True)
BELOW = SpaceParams(SpaceConfig("below_grade"), S, outdoor_configured=True, wall_covering="bare")


def hour(h, ti=20.0, rh=60.0, **kw):
    e = psychro.vapor_pressure(ti, rh) if ti is not None else None
    return HourInputs(hour=h, air_valid=ti is not None, ti=ti, e=e, **kw)


def run(params, inputs, st_=None):
    st_ = st_ or state.CoreSpaceState()
    return st_, [advance_hour(st_, i, params) for i in inputs]


# --- Verdict guarantees (CLAUDE.md §2.10) -----------------------------------------------------


def test_attic_never_low_without_probe_and_low_with_probe() -> None:
    _, res = run(ATTIC, [hour(h, rh=30.0, to=10.0) for h in range(5)])
    assert all(r.verdict.state != "low" for r in res)
    assert "NIGHT_SKY" in res[-1].flags
    _, res_p = run(ATTIC, [hour(h, rh=30.0, to=10.0, probe_ts=15.0) for h in range(5)])
    assert res_p[-1].verdict.state == "low" and res_p[-1].verdict.band_source == "measured"


def test_interior_room_low_and_exterior_room_design_estimate() -> None:
    _, res = run(INT, [hour(0, rh=40.0)])
    assert res[0].verdict.state == "low" and res[0].verdict.band_source == "room_air"
    assert "AIR_ONLY" in res[0].flags and res[0].confidence == "medium"
    _, res_e = run(EXT, [hour(0, rh=40.0, to=0.0)])
    r = res_e[0]
    assert r.surface_method == "design" and r.surface_ts == 14.0 and "SURFACE_ESTIMATED" in r.flags


def test_crawl_bracket_bounded_and_c_cold_bound_source() -> None:
    _, res = run(CRAWL, [hour(h, rh=40.0, to=25.0, tg=15.0) for h in range(3)])
    r = res[-1]
    assert r.c_status == "full" and r.cold_bound.source is surface.ColdBoundSource.GROUND_REFERENCE
    assert (r.verdict.state, r.verdict.qualifier) == ("low", "bounded")
    assert "RIM_ESTIMATE" in r.flags and r.surface_method == "bounded"


# --- Never re-run, clock jump, gaps (P-T3, P-S6) ---------------------------------------------------


def test_clock_jump_backward_ignored_forward_paused() -> None:
    st_ = state.CoreSpaceState()
    advance_hour(st_, hour(10, rh=95.0), INT)
    m10 = st_.get_series("L").m
    assert advance_hour(st_, hour(7, rh=99.0), INT) is None  # backward: never re-run
    assert st_.get_series("L").m == m10
    r = advance_hour(st_, hour(15, rh=95.0), INT)  # forward: 11-14 paused
    assert r is not None and st_.last_processed_hour == 15
    assert st_.get_series("L").paused_hours == 4
    assert [row["valid_bits"] for row in st_.ring] == [1, 0, 0, 0, 0, 1]


# --- Hemisphere / calendar independence (P-T1) -------------------------------------------------------


def _synthetic_year(n_hours, seed=5):
    rng = random.Random(seed)
    rows = []
    for h in range(n_hours):
        to = 8.0 + 12.0 * math.cos(2 * math.pi * h / (365.25 * 24)) + 4.0 * math.sin(2 * math.pi * h / 24)
        ti = 21.0 if to < 18.0 else to + 1.0
        rh = 55.0 + 25.0 * math.sin(2 * math.pi * h / 200.0) + rng.uniform(-3, 3)
        rows.append((ti, min(rh, 100.0), to))
    return rows


def test_p_t1_hemisphere_shift_4392_hours() -> None:
    rows = _synthetic_year(2 * 365 * 24)
    shift = 4392  # 183 × 24: whole UTC days (TP)
    out = {}
    for name, offset in (("A", 0), ("B", shift)):
        st_ = state.CoreSpaceState()
        res = []
        for i, (ti, rh, to) in enumerate(rows):
            r = advance_hour(st_, hour(offset + i, ti=ti, rh=rh, to=to, tg=10.0, probe_ts=None), EXT)
            res.append((r.index, r.index_cautious, r.verdict, r.confidence, r.flags))
        out[name] = res
    assert out["A"] == out["B"]


# --- Restart round trip (P-T4) -----------------------------------------------------------------------


@settings(max_examples=20)  # TP: each example runs 2 × 320 engine hours
@given(st.integers(min_value=1, max_value=300), st.integers(min_value=0, max_value=10_000))
def test_p_t4_serialize_round_trip_is_bit_identical(cut, seed) -> None:
    rng = random.Random(seed)
    inputs = []
    for h in range(320):
        if rng.random() < 0.1:
            inputs.append(hour(h, ti=None))
        else:
            inputs.append(hour(h, ti=rng.uniform(5, 30), rh=rng.uniform(40, 100), to=rng.uniform(-10, 25), tg=12.0))
    a = state.CoreSpaceState()
    res_a = [advance_hour(a, i, CRAWL) for i in inputs]
    b = state.CoreSpaceState()
    res_b = []
    for i, inp in enumerate(inputs):
        if i == cut:
            b = state.CoreSpaceState.from_json(b.to_json())
        res_b.append(advance_hour(b, inp, CRAWL))
    assert res_a == res_b
    assert a.to_json() == b.to_json()


# --- Never zero (P-S3) -------------------------------------------------------------------------------


@given(st.lists(st.booleans(), min_size=1, max_size=60))
def test_p_s3_never_zero_on_invalid_air(valid_pattern) -> None:
    st_ = state.CoreSpaceState()
    for h, ok in enumerate(valid_pattern):
        r = advance_hour(st_, hour(h, rh=97.0) if ok else hour(h, ti=None), INT)
        if not ok:
            assert r.index is None and r.index_room_air is None and r.surface_rhs is None
            assert r.verdict.state == "unavailable" and r.risk_elevated is None
        else:
            assert r.index is not None


# --- Calibration inside the engine ---------------------------------------------------------------


def test_engine_calibrates_f_from_probe_then_uses_it() -> None:
    st_ = state.CoreSpaceState()
    h = 0
    for _day in range(8):
        for _ in range(8):
            advance_hour(st_, hour(h, ti=20.0, rh=40.0, to=0.0, probe_ts=15.0, sun_below_horizon=True), EXT)
            h += 1
        h += 24 - 8
    assert st_.calibrated_f_record["f"] == 0.75 and st_.calibrated_f_record["route"] == "probe"
    r = advance_hour(st_, hour(h, ti=20.0, rh=40.0, to=0.0), EXT)
    assert r.surface_method == "calibrated" and r.surface_ts == 15.0
