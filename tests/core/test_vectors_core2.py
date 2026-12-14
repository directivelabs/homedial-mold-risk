"""Reference vectors for the rest of the core (Test T2; spec Math §M.14, Surface §5.13).

Expected values come from tests/core/vectors.json (the reference's normative output).
Random-driven vectors re-create the reference's seeded inputs and compare outputs.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import asdict

import pytest

from custom_components.dlabs_hygrisk.core import (
    aggregate,
    diagnostics,
    freshness,
    psychro,
    series,
    solver,
    state,
    surface,
    verdict,
    vtt,
)

from .vector_data import VECTORS, assert_close

VS, S, MR, R = vtt.VERY_SENSITIVE, vtt.SENSITIVE, vtt.MEDIUM_RESISTANT, vtt.RESISTANT
H0 = 1_759_536_000.0  # an arbitrary UTC hour boundary (same as the reference)


# --- Psychrometrics and surface model ------------------------------------------------------


def test_v03_din_boundary_case() -> None:
    want = VECTORS["V03"]
    e = psychro.vapor_pressure(20.0, 50.0)
    lo, hi = -10.0, 20.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if psychro.surface_rh(e, mid)[0] > 80.0 else (lo, mid)
    theta = (lo + hi) / 2
    assert_close(theta, want["theta_si_min_C"])
    assert_close((theta + 5.0) / 25.0, want["f_Rsi"])


@pytest.mark.parametrize("f", [0.5, 0.7, 0.8])
def test_v14_room_f_examples(f: float) -> None:
    want = VECTORS["V14"][str(f)]
    ts = surface.t_f(20.0, 0.0, f)
    assert_close(ts, want["Ts"])
    assert_close(psychro.surface_rh(psychro.vapor_pressure(20.0, 50.0), ts)[0], want["RHs"])


def test_v48_neutral_cf_and_mold_indicator_parity() -> None:
    """f = 1/cf (HA docs example cf 2.0 → f 0.5 [R8a-11]); a test-only copy of the HA core
    mold_indicator math agrees before int() [R8a-02, R8a-03, R8a-04]. No site factor."""
    want = VECTORS["V48"]

    def mi_crit_rh(ti, rh, to, cf):
        k2_, k3_ = 17.62, 243.12  # [R8a-01] HA core constants (test-only copy)
        al = k2_ * ti / (k3_ + ti)
        be = k2_ * k3_ / (k3_ + ti)
        td_ = k3_ * (al + math.log(rh / 100.0)) / (be - math.log(rh / 100.0))
        tc = to + (ti - to) / cf
        alc = k2_ * tc / (k3_ + tc)
        bec = k2_ * k3_ / (k3_ + tc)
        return 100.0 * math.exp((td_ * bec - k3_ * alc) / (td_ + k3_))

    for cf in (2.0, 1.25):
        row = want[str(cf)]
        f = surface.f_from_cf(cf)
        assert f == row["f"]
        ts = surface.t_f(20.0, 0.0, f)
        rhs, _ = psychro.surface_rh(psychro.vapor_pressure(20.0, 50.0), ts)
        assert_close(ts, row["Ts"])
        assert_close(rhs, row["RHs"])
        assert int(mi_crit_rh(20.0, 50.0, 0.0, cf)) == row["MI_state"]
    rng = random.Random(46)
    worst = 0.0
    for _ in range(20000):
        ti, to, rh, cf = (
            rng.uniform(5.0, 35.0),
            rng.uniform(-30.0, 35.0),
            rng.uniform(5.0, 100.0),
            rng.uniform(1.0, 5.0),
        )
        mi = mi_crit_rh(ti, rh, to, cf)
        core, _ = psychro.surface_rh(psychro.vapor_pressure(ti, rh), to + (ti - to) / cf)
        if mi < 100.0:
            worst = max(worst, abs(core - mi))
    assert worst <= 1e-9
    assert surface.f_from_cf(0.9) is None


def test_v21_room_air_not_a_floor_below_dew_point() -> None:
    want = VECTORS["V21"]
    assert_close(psychro.dew_point(psychro.vapor_pressure(20.0, 90.0)), want["air20_90_Td"])
    assert vtt.is_favorable(20.0, 90.0, VS) is want["air20_90_L_favourable"]
    assert vtt.is_favorable(-2.0, 100.0, VS) is want["surface_-2C_favourable"]
    gl = vtt.growth_increment(0.0, 22.0, 95.0, VS)
    g2 = vtt.growth_increment(0.0, 2.0, 100.0, VS)
    assert round(gl, 7) == want["dM_L_22C_95"]
    assert round(g2, 7) == want["dM_surface_2C_100"]
    assert_close(g2 / gl, want["ratio_2C_over_L"])


def test_v27_frost_condensation_and_calibration_persistence() -> None:
    want = VECTORS["V27"]
    e = psychro.vapor_pressure(5.0, 60.0)
    cond = surface.condensation(e, -2.0)
    assert cond.kind == "frost" and cond.on is want["frost"]["Ts=-2.0 at air 5/60"]
    assert (psychro.dew_point(e) >= -2.0) is want["frost"]["Ts=-2.0 dew-only test"]
    dew = surface.condensation(e, 1.0)
    assert dew.kind == "dew" and dew.on is False
    buf = [(d, 20.0, 5.0, 15.5, True) for d in range(8) for _ in range(8)]
    first = surface.calibration_update(None, buf)
    assert_close(first.f, want["persist"]["first_f"])
    mild = [(d, 20.0, 15.0, 19.0, True) for d in range(40, 70) for _ in range(10)]
    kept = surface.calibration_update(first.f, mild)
    assert kept.status == want["persist"]["after_mild_month_status"]
    assert_close(kept.f, want["persist"]["f_kept"])
    assert kept.qualifying_hours == want["persist"]["qualifying_hours_mild"]
    day_only = [(d, 20.0, 5.0, 17.0, False) for d in range(10) for _ in range(6)]
    assert surface.calibration_update(None, day_only).status == want["day_only_excluded"]


def test_v19_calibrated_f() -> None:
    want = VECTORS["V19"]
    q48 = [(d, 20.0, 0.0, 14.0 + 0.1 * (d % 3), True) for d in range(7) for _ in range(7 if d < 6 else 6)]
    excl = [(8, 20.0, 15.0, 17.5, True)] * 9
    up = surface.calibration_update(None, q48 + excl)
    assert_close(up.f, want["f_median"])
    assert (up.status, up.qualifying_hours, up.qualifying_days) == (
        want["status"],
        want["qualifying_hours"],
        want["qualifying_days"],
    )
    nof = surface.calibration_update(None, q48 + excl, min_dt_k=-1e9)
    assert_close(nof.f, want["f_if_dT_filter_skipped_(wrong)"])
    up47 = surface.calibration_update(None, q48[1:] + excl)
    assert (up47.f, up47.status) == (want["47_hours_7_days"], want["47_hours_status"])
    q6d = [(d, 20.0, 0.0, 14.0 + 0.1 * (d % 3), True) for d in range(6) for _ in range(8)]
    up6 = surface.calibration_update(None, q6d + excl)
    assert (up6.f, up6.status) == (want["48_hours_6_days"], want["6_days_status"])


def test_spot_calibration_needs_three_days() -> None:
    one_day = [(0, 14.0, 20.0, 0.0)] * 5
    assert surface.spot_calibration(one_day) is None
    three = [(d, 14.0, 20.0, 0.0) for d in range(3)]
    assert surface.spot_calibration(three) == pytest.approx(0.7)
    mild = [(d, 18.0, 20.0, 15.0) for d in range(5)]  # Ti − To = 5 K: not qualifying
    assert surface.spot_calibration(mild) is None


@pytest.mark.parametrize(("tg", "above"), [(15.0, None), (22.0, None), (22.0, 20.0)])
def test_v28_crawl_cold_bound_warm_regime(tg, above) -> None:
    want = VECTORS["V28"][f"Tg{tg}_above{above}"]
    cb = surface.cold_bound(surface.ColdBoundKind.CRAWL, 24.0, tg, 30.0, ti_above=above)
    assert_close(cb.t_cold, want["t_cold"])
    assert {k: round(v, 3) for k, v in cb.parts.items()} == want["parts"]


def test_v28_crawl_cold_side() -> None:
    want = VECTORS["V28"]["winter_Tcrawl12_Tg15_To0"]
    cb = surface.cold_bound(surface.ColdBoundKind.CRAWL, 12.0, 15.0, 0.0)
    assert_close(cb.t_cold, want["t_cold"])
    assert {k: round(v, 3) for k, v in cb.parts.items()} == want["parts"]
    assert cb.source is surface.ColdBoundSource.OUTDOOR


def test_v26_learned_ground_reference() -> None:
    want = VECTORS["V26"]
    for amp in (5.0, 10.0, 15.0, 20.0):
        days = []
        for d in range(0, 401):
            val = 10.0 - amp * math.cos(2 * math.pi * (d - 250) / 365.25)
            valid = not (232 <= d < 268)
            days.append((d, 24 if valid else 0, val if valid else None))
        last = [m for (_, _, m) in days[-365:] if m is not None]
        res = surface.learned_tg(days)
        row = want[str(amp)]
        assert_close(sum(last) / len(last) - 10.0, row["plain_365d_window_bias_K"])
        assert abs(res.value - 10.0) <= 0.0005
        assert (res.span_days, res.max_gap_days) == (row["span_days"], row["max_gap"])
    assert surface.learned_tg([(d, 24, 10.0) for d in range(364)]).value is None
    gap = [(d, 24, 10.0) if not (100 <= d < 150) else (d, 0, None) for d in range(420)]
    assert surface.learned_tg(gap).value is None
    north = surface.learned_tg([(d, 24, 10.0 + 12 * math.cos(2 * math.pi * d / 365.25)) for d in range(400)])
    south = surface.learned_tg([(d, 24, 10.0 - 12 * math.cos(2 * math.pi * d / 365.25)) for d in range(400)])
    assert [round(north.value, 3), round(south.value, 3)] == want["north_vs_south_twin"]


def test_v29_probe_frozen_and_flag_persistence() -> None:
    want = VECTORS["V29"]
    h = 3600.0
    now = 1000 * h
    assert freshness.probe_frozen(now, now - 30 * h, 3.0, None) is want["stuck_probe_air_cycles_3K"]
    assert freshness.probe_frozen(now, now - 30 * h, 0.4, 0.6) is want["steady_space_all_still"]
    assert freshness.probe_frozen(now, now - 20 * h, 5.0, 5.0) is want["under_24h"]
    assert freshness.probe_frozen(now, now - 30 * h, None, None) is False
    assert surface.persisted_flag(False, [True, False, True, False]) is want["flag_toggle_TFTF"]
    assert surface.persisted_flag(False, [False, True, True, True]) is want["flag_raise_TTT"]
    assert surface.persisted_flag(True, [True, True, False]) is want["flag_hold_on_TTF"]


# --- Solver -------------------------------------------------------------------------------------


@pytest.mark.parametrize("cls_key", sorted(vtt.CLASSES))
def test_v13_critical_surface_temperature(cls_key: str) -> None:
    e = psychro.vapor_pressure(23.0, 55.0)
    res = solver.critical_surface_temp(e, vtt.CLASSES[cls_key])
    assert res.reason is None
    assert_close(res.value, VECTORS["V13"][cls_key])


def test_v13_reasons_and_rooms() -> None:
    want = VECTORS["V13"]
    R_ = solver.SolverReason
    assert solver.critical_surface_temp(psychro.e_w(-3.0), VS).reason is R_.NO_GROWTH_TEMPERATURE
    assert solver.critical_surface_temp(psychro.vapor_pressure(20.0, 20.0), VS).reason is R_.NO_GROWTH_TEMPERATURE
    assert solver.critical_surface_temp(0.0, VS).reason is R_.INPUT_INVALID
    assert solver.critical_surface_temp(None, VS).reason is R_.INPUT_INVALID
    e46 = 6.112 * math.exp(17.62 * -46.0 / (243.12 - 46.0))  # e_w(-46) outside the Magnus range
    assert solver.critical_surface_temp(e46, VS).reason is R_.OUT_OF_RANGE
    e_room = psychro.vapor_pressure(20.0, 50.0)
    assert_close(solver.critical_surface_temp(e_room, VS).value, want["VS_room_20C_50pct"])
    assert_close(solver.critical_surface_temp(e_room, MR).value, want["MR_room_20C_50pct"])
    assert all(
        solver.critical_surface_temp(psychro.e_w(x * 0.5), c_).reason is R_.NO_GROWTH_TEMPERATURE
        for x in range(-40, 1)
        for c_ in vtt.CLASSES.values()
    )
    band = solver.tolerance_band(23.0, 55.0, VS, 0.6, 5.0)
    assert_close(band.low, want["VS_tolerance_band_low_high"][0])
    assert_close(band.high, want["VS_tolerance_band_low_high"][1])
    no_low = solver.tolerance_band(20.0, 22.0, VS, 0.6, 5.0)  # some corners have no root
    assert no_low.low is None


def test_v47_warmest_root_at_the_join() -> None:
    want = VECTORS["V47"]
    assert round(vtt.rh_crit(20.0, VS) - VS.rhcrit_plateau_pct, 5) == want["VS_step_at_20C"]
    assert round(vtt.rh_crit(7.0, MR) - MR.rhcrit_plateau_pct, 5) == want["MR_step_at_7C"]
    assert_close(solver.critical_surface_temp(0.8002 * psychro.e_w(20.0), VS).value, want["VS_critical_T_warmest"])
    assert_close(solver.critical_surface_temp(0.85007 * psychro.e_w(7.0), MR).value, want["MR_critical_T_warmest"])


def test_v45_dip_reference_value() -> None:
    assert_close(
        solver.critical_surface_temp(psychro.vapor_pressure(23.0, 55.0), VS).value,
        VECTORS["V45"]["generic_e_literal"],
    )


# --- Series C ---------------------------------------------------------------------------------


def test_v15_envelope_chooses_dew_point() -> None:
    want = VECTORS["V15"]
    s = vtt.SeriesState()
    e = psychro.vapor_pressure(20.0, 60.0)
    res = series.envelope_step(s, 5.0, 20.0, e, VS, 0.1)
    assert_close(psychro.dew_point(e), want["Td"])
    assert_close(res.ts, want["chosen_Ts"])
    assert round(res.dm, 7) == want["chosen_dM"]
    assert round(vtt.growth_increment(0.0, 5.0, 100.0, VS), 7) == want["dM_at_T_cold_5C"]
    assert res.favorable and s.tau == 0


@pytest.mark.parametrize("tg", [-3.0, 8.0, 27.0])
def test_v24_ground_coupled_c_partial_and_collapsed(tg: float) -> None:
    want = VECTORS["V24"][str(tg)]
    ti, rh = 21.0, 50.0
    e = psychro.vapor_pressure(ti, rh)
    cb = surface.cold_bound(surface.ColdBoundKind.BELOW_GRADE, ti, tg, None)
    sc, sl = vtt.SeriesState(), vtt.SeriesState()
    for _ in range(30 * 24):
        series.envelope_step(sc, cb.t_cold, ti, e, VS, 0.1)
        vtt.step_surface(sl, ti, rh, VS, 0.1)
    assert_close(cb.t_cold, want["t_cold"])
    assert (cb.collapsed, cb.partial) == (want["collapsed_to_L"], want["partial"])
    assert not cb.available  # partial or collapsed C is passed to the verdict as None
    assert_close(sc.m, want["M_C_30d"])
    assert_close(sl.m, want["M_L_30d"])
    assert (sc.m > 2.0) is want["possible_binary"]


def test_v25_envelope_range_handling() -> None:
    want = VECTORS["V25"]
    s3 = vtt.SeriesState(m=1.0)
    assert series.envelope_step(s3, 30.0, 65.0, None, VS, 0.1).outcome == want["attic_air65_C_outcome"]
    assert s3.m == want["attic_air65_C_M"]
    s4 = vtt.SeriesState(m=1.0)
    assert series.envelope_step(s4, -60.0, -50.0, None, VS, 0.1).outcome == want["attic_air-50_C_outcome"]
    assert round(s4.m, 7) == want["attic_air-50_C_M"]
    s5 = vtt.SeriesState(m=1.0)
    assert series.envelope_step(s5, 55.0, 70.0, 10.0, VS, 0.1).outcome is vtt.StepOutcome.HELD_HOT


def test_v46_m_l_can_exceed_m_c() -> None:
    want = VECTORS["V46"]
    e1, ed = psychro.vapor_pressure(22.0, 79.9), psychro.vapor_pressure(22.0, 60.0)
    lo, c_ = vtt.SeriesState(m=2.0, tau=10), vtt.SeriesState(m=2.0, tau=10)
    o_l = vtt.step_from_e(lo, 22.0, e1, VS, 0.1)
    o_c = series.envelope_step(c_, 21.9, 22.0, e1, VS, 0.1)
    for _ in range(6):
        vtt.step_from_e(lo, 22.0, ed, VS, 0.1)
        series.envelope_step(c_, 21.9, 22.0, ed, VS, 0.1)
    a = want["timer_reset_VS_k3_0.1"]
    assert (o_l, o_c.outcome, o_c.dm) == (a["hour1_L"], a["hour1_C"], a["hour1_C_dM"])
    assert (round(lo.m, 7), round(c_.m, 7), round(lo.m - c_.m, 7)) == (a["M_L"], a["M_C"], a["M_L_minus_M_C"])
    lb, cb = vtt.SeriesState(m=0.999), vtt.SeriesState(m=1.0)
    eb = psychro.e_w(50.0) * 0.999999
    vtt.step_from_e(lb, 50.0, eb, S, 0.1)
    series.envelope_step(cb, 50.0, 50.0, eb, S, 0.1)
    b = want["k1_switch_S_50C_100pct"]
    assert (round(lb.m, 7), round(cb.m, 7), round(lb.m - cb.m, 7)) == (b["M_L"], b["M_C"], b["M_L_minus_M_C"])


def test_tv_cenv_candidate_rule_within_2pct_of_grid() -> None:
    """TV-CENV: the ≥ 201-point + dew point candidate set gets within 2 % of a 2,001-point
    grid maximum in ≥ 99.9 % of seeded random growing cases (TP: 2,000 cases in CI)."""
    rng = random.Random(2001)
    ok = total = 0
    while total < 2000:
        ti = rng.uniform(2.0, 45.0)
        rh = rng.uniform(50.0, 100.0)
        t_cold = rng.uniform(-10.0, ti)
        m = rng.uniform(0.0, 5.0)
        e = psychro.vapor_pressure(ti, rh)

        def best(cands, e=e, m=m):
            vals = []
            for t in cands:
                if 0 < t <= 50:
                    rhs, _ = psychro.surface_rh(e, t)
                    if vtt.is_favorable(t, rhs, VS):
                        vals.append(vtt.growth_increment(m, t, rhs, VS))
            return max(vals, default=0.0)

        fine = best([t_cold + (ti - t_cold) * i / 2000 for i in range(2001)])
        if fine <= 0:
            continue
        total += 1
        got = best(series.envelope_candidates(t_cold, ti, e, 201))
        ok += got >= 0.98 * fine
    assert ok / total >= 0.999


def test_step_estimate_counts_hours_by_method() -> None:
    s = vtt.SeriesState()
    e = psychro.vapor_pressure(20.0, 60.0)
    series.step_estimate(s, 14.0, e, "design", VS, 0.1)
    series.step_estimate(s, 20.0, e, "room_air", VS, 0.1)
    series.step_estimate(s, None, e, None, VS, 0.1)
    assert s.hours_by_method == {"design": 1, "room_air": 1}
    assert s.paused_hours == 1
    with pytest.raises(ValueError):
        series.step_estimate(s, 14.0, e, "guess", VS, 0.1)


# --- Aggregation, restart, backfill -----------------------------------------------------------


def test_v16_hourly_aggregation() -> None:
    want = VECTORS["V16"]
    t_s = [(H0 - 600, 18.0), (H0 + 1200, 22.0), (H0 + 2700, 20.0)]
    rh_s = [(H0 - 900, 80.0), (H0 + 1800, 50.0)]
    ag = aggregate.aggregate_hour(t_s, rh_s, H0)
    assert_close(ag.t_mean, want["t_mean"])
    assert_close(ag.e_mean, want["e_mean"])
    assert_close(ag.rh_equiv, want["rh_equiv"])
    acc = aggregate.HourAccumulator(H0 - 3600.0)
    for t, k, v in sorted([(t, "T", v) for t, v in t_s] + [(t, "RH", v) for t, v in rh_s]):
        acc.report(k, t, v)
    hr = next(h for h in acc.advance(H0 + 3600.0) if h.hour_start == H0)
    assert abs(hr.t_mean - ag.t_mean) < 1e-12 and abs(hr.e_mean - ag.e_mean) < 1e-12
    assert aggregate.aggregate_hour([(H0 + 2100, 20.0)], [(H0 - 100, 50.0)], H0).valid is False
    assert aggregate.aggregate_hour([(H0 - 7300, 20.0)], [(H0 - 7300, 50.0)], H0).valid is False
    hot = aggregate.aggregate_hour([(H0 - 60, 65.0)], [(H0 - 60, 20.0)], H0)
    acc_h = aggregate.HourAccumulator(H0 - 3600.0)
    acc_h.report("T", H0 - 60, 65.0)
    acc_h.report("RH", H0 - 60, 20.0)
    hr_h = next(h for h in acc_h.advance(H0 + 3600.0) if h.hour_start == H0)
    assert hot.valid and hr_h.valid and hot.e_mean is None and hr_h.e_mean is None
    assert hot.rh_equiv is None


def test_v42_ha_stop_cuts_holds() -> None:
    want = VECTORS["V42"]
    h10, h11, h12 = H0, H0 + 3600, H0 + 7200
    ts = [(h10 + 600, 21.0), (h10 + 3000, 21.0), (h11 + 4800, 21.5)]
    rs = [(h10 + 600, 60.0), (h10 + 3000, 60.0), (h11 + 4800, 61.0)]
    assert aggregate.aggregate_hour(ts, rs, h11).valid is want["hour11_valid_without_cut_(wrong)"]
    cut11 = aggregate.aggregate_hour(ts, rs, h11, stops=[h11])
    assert (cut11.valid, cut11.coverage_s) == (want["hour11_valid_with_cut"], want["hour11_coverage_with_cut_s"])
    cut12 = aggregate.aggregate_hour(ts, rs, h12, stops=[h11])
    assert (cut12.valid, cut12.coverage_s) == (want["hour12_valid_with_cut"], want["hour12_coverage_with_cut_s"])
    assert aggregate.aggregate_hour(ts, rs, h10, stops=[h11]).valid is want["hour10_valid_with_cut"]
    # The accumulator's stop() clears every hold: same answer live.
    acc = aggregate.HourAccumulator(h10)
    for (t, tv), (_, rv) in zip(ts[:2], rs[:2], strict=True):
        acc.report("T", t, tv)
        acc.report("RH", t, rv)
    closed = acc.stop(h11)
    closed += acc.advance(h12)
    assert [h.valid for h in closed] == [True, False]


def test_v43_backfill_rules() -> None:
    want = VECTORS["V43"]
    stale = 7200.0
    hrs = [H0 + k * 3600.0 for k in range(6)]
    live_t = [(H0 + k * 3000.0, 21.0) for k in range(8)]
    live_r = [(H0 + k * 3000.0, 60.0) for k in range(8)]

    def bf_valid(rows_t, rows_r, h):
        segs_t = aggregate.backfill_segments(rows_t, h, h + 3600.0, stale)
        segs_r = aggregate.backfill_segments(rows_r, h, h + 3600.0, stale)
        return aggregate.joint_coverage(segs_t, segs_r) >= 1800

    assert sum(aggregate.aggregate_hour(live_t, live_r, h).valid for h in hrs) == want["live_valid_hours"]
    row_t, row_r = [(live_t[0][0], live_t[-1][0], 21.0)], [(live_r[0][0], live_r[-1][0], 60.0)]
    assert sum(bf_valid(row_t, row_r, h) for h in hrs) == want["backfill_last_reported_ts_(normative_Part2_H)"]
    nul_t, nul_r = [(live_t[0][0], None, 21.0)], [(live_r[0][0], None, 60.0)]
    assert sum(bf_valid(nul_t, nul_r, h) for h in hrs) == want["backfill_last_reported_NULL_(no_later_report)"]
    amb = aggregate.backfill_ambiguous_spans(row_t, stale) + aggregate.backfill_ambiguous_spans(row_r, stale)
    assert sum(aggregate.hour_is_ambiguous(amb, h, h + 3600.0) for h in hrs) == want["steady_sensor_ambiguous_hours"]
    sil = [H0, H0 + 3000.0, H0 + 18000.0, H0 + 21000.0]
    sil_t, sil_r = [(t, 21.0) for t in sil], [(t, 60.0) for t in sil]
    srow_t, srow_r = [(sil[0], sil[-1], 21.0)], [(sil[0], sil[-1], 60.0)]
    samb = aggregate.backfill_ambiguous_spans(srow_t, stale) + aggregate.backfill_ambiguous_spans(srow_r, stale)
    live = [aggregate.aggregate_hour(sil_t, sil_r, h).valid for h in hrs]
    bf = [bf_valid(srow_t, srow_r, h) for h in hrs]
    am = [aggregate.hour_is_ambiguous(samb, h, h + 3600.0) for h in hrs]
    doc = want["silent_then_rereport_(documentation)"]
    assert (sum(live), sum(bf), sum(am)) == (
        doc["live_valid_hours"],
        doc["backfill_valid_hours"],
        doc["ambiguous_hours"],
    )
    assert sum(1 for a, b, m in zip(live, bf, am, strict=True) if a != b and not m) == 0


def test_v18_store_round_trip_hour_boundary() -> None:
    want = VECTORS["V18"]
    seq = [((25.0, 98.0) if (h % 24) < 16 else (15.0, 73.0)) if h % 97 else (None, None) for h in range(2000)]
    a, b = vtt.SeriesState(), vtt.SeriesState()
    for i, (t, r) in enumerate(seq):
        vtt.step_surface(a, t, r, VS, 0.1)
        if i == 999:
            st = state.CoreSpaceState()
            st.put_series("L", b)
            b = state.CoreSpaceState.from_json(st.to_json()).get_series("L")
        vtt.step_surface(b, t, r, VS, 0.1)
    assert repr(a.m) == want["M_uninterrupted"] == repr(b.m)
    assert a.tau == b.tau


def test_v18b_mid_hour_restart() -> None:
    want = VECTORS["V18b"]
    rng = random.Random(11)
    events = []
    t = H0
    while t < H0 + 6 * 3600:
        t += rng.uniform(60.0, 900.0)
        events.append((t, "T", round(rng.uniform(18.0, 26.0), 2)))
        if rng.random() < 0.7:
            events.append((t + rng.uniform(0, 30), "RH", round(rng.uniform(55.0, 98.0), 1)))
    events.sort()
    t_cut = H0 + 2 * 3600 + 1234.5

    def run(cut: bool):
        acc = aggregate.HourAccumulator(H0)
        ser = vtt.SeriesState()
        hours = []

        def close(lst):
            for h in lst:
                hours.append((h.hour_start, h.valid, h.t_mean, h.e_mean))
                vtt.step_from_e(ser, h.t_mean if h.valid else None, h.e_mean, VS, 0.1, air_valid=h.valid)

        done = False
        for tt, k, v in events:
            if cut and not done and tt > t_cut:
                close(acc.advance(t_cut))
                acc = aggregate.HourAccumulator.from_dict(json.loads(json.dumps(acc.to_dict())))
                ser = vtt.SeriesState(**json.loads(json.dumps(asdict(ser))))
                done = True
            close(acc.report(k, tt, v))
        close(acc.advance(H0 + 6 * 3600))
        return hours, ser

    h1, s1 = run(False)
    h2, s2 = run(True)
    assert (len(h1), sum(1 for x in h1 if x[1])) == (want["hours_closed"], want["valid_hours"])
    assert h1 == h2
    assert repr(s1.m) == want["M_uninterrupted"] == repr(s2.m)


# --- Diagnostics ---------------------------------------------------------------------------------


def test_v17_wood_emc() -> None:
    want = VECTORS["V17"]
    for key, (t, rh) in {
        "21.1C/80": (21.1, 80),
        "21.1C/85": (21.1, 85),
        "21.1C/50": (21.1, 50),
        "26.7C/80": (26.7, 80),
        "26.7C/95": (26.7, 95),
    }.items():
        assert_close(diagnostics.wood_emc_pct(t, rh), want[key])
    assert diagnostics.wood_emc_checked(21.1, 96.0) is want["checked_21.1C/96 (outside Table 4-2)"]
    assert diagnostics.wood_emc_checked(None, 50.0) is None
    # External cross-check: Wood Handbook Table 4-2 [R5-03, R5-04], within 0.1 % MC.
    for (t, rh), table in {(21.1, 80): 16.0, (21.1, 50): 9.2, (26.7, 95): 23.6}.items():
        assert abs(diagnostics.wood_emc_pct(t, rh) - table) <= 0.1


# --- Verdict (V40) --------------------------------------------------------------------------------


def _kind(space_type, ground="none", ext="no"):
    return verdict.space_kind(surface.SpaceConfig(space_type, ground, ext))


def test_v40_verdict_rows() -> None:
    want = VECTORS["V40"]
    room, bath = _kind("room", ext="yes"), _kind("bathroom")
    crawl, attic, base = _kind("crawl_space"), _kind("attic"), _kind("below_grade")
    slab, notsure = _kind("room", "slab"), _kind("room", "not_sure")
    gi_ext = verdict.glue_verdict_inputs(0.4, None, None, "unavailable")
    gi_crawl = verdict.glue_verdict_inputs(3.5, None, None, "unavailable")
    gi_partial = verdict.glue_verdict_inputs(None, None, 0.5, "partial")
    gi_collapsed = verdict.glue_verdict_inputs(None, None, 0.5, "collapsed")
    V = verdict.verdict
    cases = {
        "room_ext_E1.5_calibrated": V(1.2, 1.5, 2.4, False, "calibrated", room),
        "room_interior_L=E=0.8": V(0.8, 0.8, None, False, "room_air", room, interior_room=True),
        "bathroom_interior_L=E=0.5": V(0.5, 0.5, None, False, "room_air", bath, interior_room=True),
        "bathroom_ext_no_outdoor_L0.5": V(0.5, None, None, False, None, bath),
        "bathroom_ext_no_outdoor_L2.5": V(2.5, None, None, False, None, bath),
        "crawl_L2.5_C_None": V(2.5, None, None, False, None, crawl),
        "crawl_L3.5_C_None": V(3.5, None, None, False, None, crawl),
        "crawl_L2.5_C3.5": V(2.5, None, 3.5, False, None, crawl),
        "crawl_L1.5_C2.5": V(1.5, None, 2.5, False, None, crawl),
        "crawl_L0.5_C0.8": V(0.5, None, 0.8, False, None, crawl),
        "crawl_L0.5_C1.5": V(0.5, None, 1.5, False, None, crawl),
        "crawl_L3.2_C3.6": V(3.2, None, 3.6, False, None, crawl),
        "attic_L0.5_C0.8_no_probe": V(0.5, None, 0.8, False, None, attic),
        "attic_probe_E0.5": V(0.5, 0.5, 0.9, True, "measured", attic),
        "below_grade_L0.5_C_None": V(0.5, None, None, False, None, base),
        "room_on_slab_L0.5_C0.7": V(0.5, 0.5, 0.7, False, "room_air", slab),
        "L_None": V(None, 0.5, 0.5, False, None, room),
        "room_ext_outdoor_lost_4h_storedE0.4_L0.5": V(0.5, *gi_ext, False, None, room),
        "room_ext_outdoor_lost_4h_storedE0.4_L2.5": V(2.5, *gi_ext, False, None, room),
        "crawl_stale_probe_storedE3.5_L0.5_C_unavailable": V(0.5, *gi_crawl, False, None, crawl),
        "crawl_L0.5_partial_C0.5": V(0.5, *gi_partial, False, None, crawl),
        "below_grade_L0.5_collapsed_C0.5": V(0.5, *gi_collapsed, False, None, base),
        "room_ground_not_sure_L0.5_C_None": V(0.5, None, None, False, None, notsure),
        "room_ground_not_sure_L0.5_C0.7": V(0.5, None, 0.7, False, None, notsure),
    }
    for key, got in cases.items():
        assert [got.state, got.qualifier, got.band_source] == want[key], key
    assert asdict(notsure) == want["room_ground_not_sure_kind"]
    assert verdict.band(1.0) == want["M=1.0_band"]
    assert verdict.band(3.0) == want["M=3.0_band"]
    assert verdict.band(3.5, shifted=True) == want["M=3.5_shifted"]
    assert verdict.near_boundary(1.6) is want["near_boundary_M1.6"]
    assert verdict.near_boundary(1.5) is want["near_boundary_M1.5"]
    assert verdict.band_rank("elevated") > verdict.band_rank("watch")


def test_v40_exhaustive_low_bounded_check() -> None:
    want = VECTORS["V40"]["exhaustive_verdict_low_bounded_check"]
    grid = (0.0, 0.5, 1.0, 1.0001, 1.5, 2.0, 2.0001, 2.5, 3.0, 3.0001, 3.5, 4.0, 4.5, 6.0)
    kinds = [
        _kind("crawl_space"),
        _kind("attic"),
        _kind("below_grade"),
        _kind("garage"),
        _kind("room", "slab"),
        _kind("room", "below_grade"),
        _kind("room", "not_sure"),
    ]
    n = n_lb = bad = 0
    for k in kinds:
        for sh in (False, True):
            for ml in grid:
                for mc in (*grid, None):
                    out = verdict.verdict(ml, None, mc, False, None, k, sh)
                    n += 1
                    both_low = verdict.band(ml, sh) == "low" and verdict.band(mc, sh) == "low"
                    if (out.state, out.qualifier) == ("low", "bounded"):
                        n_lb += 1
                        bad += not both_low
                    elif both_low and not k.attic:
                        bad += 1
    assert (n, n_lb, bad) == (want["cases"], want["low_bounded_outputs"], want["violations"])
