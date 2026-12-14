"""Core pieces the HA glue drives (spec HA §7.13, §7.14; Math §M.8; canonical §F, §G, §H).

- ScalarAccumulator: the "other means" (probe, outdoor T) with the same hold rule as air.
- HourAccumulator.until / ScalarAccumulator.until: frozen onset cuts the hold (D-10).
- InputTracker: update rules 1-4 of HA §7.13; status order invalid > stale > frozen > ok.
- site_close_hour: To_24, T_g learning by fixed UTC days, NEAR_GRADE_COLDER persistence,
  thermal regime; never re-run; skipped hours carry no data.
Values are generic synthetic numbers (CLAUDE.md §2.7).
"""

from __future__ import annotations

import math

import pytest

from custom_components.dlabs_hygrisk.core import const as c
from custom_components.dlabs_hygrisk.core import freshness as fr
from custom_components.dlabs_hygrisk.core import series
from custom_components.dlabs_hygrisk.core.aggregate import HourAccumulator, ScalarAccumulator
from custom_components.dlabs_hygrisk.core.state import SiteState, StoreUnreadable
from custom_components.dlabs_hygrisk.core.surface import Regime

H = c.HOUR_S.value
MIN_COV = c.HOUR_MIN_COVERAGE_S.value
STALE = c.STALE_SENSOR_S.value
FROZEN = c.FROZEN_LIMIT_S.value


# --- ScalarAccumulator ---------------------------------------------------------------------


def test_scalar_mean_is_time_weighted() -> None:
    acc = ScalarAccumulator(hour_start=0.0)
    acc.report(0.0, 10.0)
    acc.report(H / 4, 20.0)
    (hour,) = acc.advance(H)
    assert hour.valid
    assert hour.mean == pytest.approx(0.25 * 10.0 + 0.75 * 20.0, abs=1e-12)
    assert hour.coverage_s == H


def test_scalar_coverage_boundary_is_inclusive() -> None:
    acc = ScalarAccumulator(hour_start=0.0)
    acc.report(H - MIN_COV, 5.0)
    (hour,) = acc.advance(H)
    assert hour.valid and hour.coverage_s == MIN_COV
    acc2 = ScalarAccumulator(hour_start=0.0)
    acc2.report(H - MIN_COV + 1, 5.0)
    (hour2,) = acc2.advance(H)
    assert not hour2.valid and hour2.mean is None


def test_scalar_invalid_value_never_counts_and_never_zero() -> None:
    acc = ScalarAccumulator(hour_start=0.0)
    acc.report(0.0, None)
    (hour,) = acc.advance(H)
    assert not hour.valid and hour.mean is None and hour.coverage_s == 0


def test_scalar_stale_limit_cuts_hold() -> None:
    acc = ScalarAccumulator(hour_start=0.0, stale_s=MIN_COV)
    acc.report(0.0, 7.0)
    (h0,) = acc.advance(H)
    assert h0.coverage_s == MIN_COV


def test_scalar_until_and_stop_cut_hold() -> None:
    acc = ScalarAccumulator(hour_start=0.0)
    acc.report(0.0, 7.0)
    acc.set_until(0.0, H / 4)
    (h0,) = acc.advance(H)
    assert h0.coverage_s == H / 4
    acc = ScalarAccumulator(hour_start=0.0)
    acc.report(0.0, 7.0)
    acc.stop(H / 4)
    (h1,) = acc.advance(H)
    assert h1.coverage_s == H / 4


def test_scalar_round_trip_mid_hour() -> None:
    a = ScalarAccumulator(hour_start=0.0)
    a.report(0.0, 3.0)
    a.advance(H / 3)
    b = ScalarAccumulator.from_dict(a.to_dict())
    assert a.advance(H) == b.advance(H)


def test_set_until_integrates_under_old_expiry_first() -> None:
    acc = ScalarAccumulator(hour_start=0.0)
    acc.report(0.0, 4.0)
    acc.set_until(H / 2, H / 4)  # decided at H/2: the past half hour already counted
    (hour,) = acc.advance(H)
    assert hour.coverage_s == H / 2


# --- HourAccumulator.until (air pair frozen onset) -----------------------------------------


def test_air_pair_until_cuts_joint_coverage() -> None:
    acc = HourAccumulator(hour_start=0.0)
    acc.report("T", 0.0, 20.0)
    acc.report("RH", 0.0, 50.0)
    acc.set_until(0.0, H - MIN_COV)
    (hour,) = acc.advance(H)
    assert hour.coverage_s == H - MIN_COV
    assert hour.valid  # exactly the minimum coverage
    acc.set_until(H, None)
    acc2 = HourAccumulator.from_dict(acc.to_dict())
    assert acc2.until is None


def test_air_pair_until_round_trip() -> None:
    acc = HourAccumulator(hour_start=0.0)
    acc.set_until(0.0, 123.0)
    assert HourAccumulator.from_dict(acc.to_dict()).until == 123.0


# --- Frozen onsets ------------------------------------------------------------------------


def test_frozen_onsets() -> None:
    assert fr.air_frozen_from(10.0, 20.0, FROZEN) == 20.0 + FROZEN
    assert fr.air_frozen_from(None, 20.0, FROZEN) is None
    assert fr.single_frozen_from(5.0, FROZEN) == 5.0 + FROZEN
    assert fr.single_frozen_from(None, FROZEN) is None
    # Consistent with the strict ">" rule of air_pair_frozen.
    onset = fr.air_frozen_from(0.0, 0.0, FROZEN)
    assert not fr.air_pair_frozen(onset, 0.0, 0.0, FROZEN)
    assert fr.air_pair_frozen(onset + 1, 0.0, 0.0, FROZEN)


# --- InputTracker (HA §7.13) --------------------------------------------------------------


def test_tracker_rule1_report_and_value_change() -> None:
    t = fr.InputTracker()
    assert t.on_report(100.0, 20.0)
    assert (t.last_value, t.last_value_change, t.last_report_seen) == (20.0, 100.0, 100.0)
    assert not t.on_report(200.0, 20.0)  # same value: a report, not a change
    assert (t.last_value_change, t.last_report_seen) == (100.0, 200.0)
    assert not t.on_report(300.0, None)  # unknown/unavailable: a report, never a value
    assert t.last_value == 20.0 and t.last_report_seen == 300.0


def test_tracker_rule2_heartbeat_last_reported() -> None:
    t = fr.InputTracker(last_value=1.0, last_value_change=0.0, last_report_seen=50.0)
    assert not t.on_unchanged_report(40.0, started_at=10.0)  # older than seen
    assert not t.on_unchanged_report(60.0, started_at=70.0)  # before HA started
    assert t.on_unchanged_report(80.0, started_at=70.0)
    assert t.last_report_seen == 80.0 and t.last_value_change == 0.0


def test_tracker_rule3_startup_keeps_times() -> None:
    t = fr.InputTracker(last_value=1.0, last_value_change=5.0, last_report_seen=6.0)
    assert not t.on_startup_read(100.0, 1.0)
    assert (t.last_value_change, t.last_report_seen) == (5.0, 6.0)
    assert t.on_startup_read(100.0, 2.0)
    assert (t.last_value, t.last_value_change, t.last_report_seen) == (2.0, 100.0, 6.0)


def test_tracker_rule4_seed_and_round_trip() -> None:
    t = fr.InputTracker()
    t.seed(None, 3.0)
    assert t.last_value is None
    t.seed(4.0, 3.0)
    assert (t.last_value, t.last_value_change, t.last_report_seen) == (4.0, 3.0, None)
    assert fr.InputTracker.from_dict(t.to_dict()) == t
    assert fr.InputTracker.from_dict(None) == fr.InputTracker()


def test_status_order() -> None:
    t = fr.InputTracker(last_value=1.0, last_value_change=0.0, last_report_seen=0.0)
    assert fr.status(10.0, t, False, STALE, None) is fr.Status.INVALID
    assert fr.status(STALE + 1, t, True, STALE, None) is fr.Status.STALE
    assert fr.status(STALE, t, True, STALE, None) is fr.Status.OK  # strict ">"
    assert fr.status(10.0, t, True, STALE, 5.0) is fr.Status.FROZEN
    assert fr.status(5.0, t, True, STALE, 5.0) is fr.Status.OK
    assert fr.status(0.0, fr.InputTracker(), True, STALE, None) is fr.Status.STALE  # never seen


# --- Site hour ----------------------------------------------------------------------------


def _run_site(site: SiteState, hours: range, to_fn, tg_entered=None):
    out = None
    for h in hours:
        out = series.site_close_hour(site, h, to_fn(h), None, tg_entered)
    return out


def test_site_never_reruns_and_skipped_hours_have_no_data() -> None:
    site = SiteState()
    assert series.site_close_hour(site, 10, 5.0, None, None) is not None
    assert series.site_close_hour(site, 10, 6.0, None, None) is None
    assert series.site_close_hour(site, 9, 6.0, None, None) is None
    series.site_close_hour(site, 13, 6.0, None, None)
    assert [r for r in site.to_ring] == [[10, 5.0], [11, None], [12, None], [13, 6.0]]


def test_site_to24_needs_minimum_valid_hours() -> None:
    need = c.TO24_MIN_VALID_H.value
    site = SiteState()
    r = _run_site(site, range(need - 1), lambda h: 4.0)
    assert r.to24 is None and r.regime is Regime.UNKNOWN
    r = series.site_close_hour(site, need - 1, 4.0, None, None)
    assert r.to24 == pytest.approx(4.0)


def test_site_regime_from_data() -> None:
    site = SiteState()
    band = c.REGIME_SIMILAR_K.value
    r = None
    for h in range(c.TO24_WINDOW_H.value):
        r = series.site_close_hour(site, h, 20.0 - 2 * band, 20.0, None)
    assert r.regime is Regime.OUTDOOR_COLDER
    assert r.tref24 == pytest.approx(20.0)


def test_site_entered_tg_wins_and_none_without_data() -> None:
    site = SiteState()
    r = series.site_close_hour(site, 0, 1.0, None, None)
    assert (r.tg, r.tg_source) == (None, "none")
    r = series.site_close_hour(site, 1, 1.0, None, 9.5)
    assert (r.tg, r.tg_source) == (9.5, "entered")


def test_site_learns_tg_after_min_valid_days_without_calendar() -> None:
    hpd = c.HOURS_PER_DAY.value
    days = c.TG_MIN_VALID_DAYS.value
    site = SiteState()

    def to_fn(h: int) -> float:
        return 12.0 + 6.0 * math.sin(math.tau * h / (hpd * c.YEAR_DAYS.value))

    r = _run_site(site, range(hpd * days), to_fn)  # the last day is still open
    assert r.tg_source == "none"
    r = _run_site(site, range(hpd * days, hpd * (days + 1)), to_fn)  # closes day `days`
    assert r.tg_source == "learned"
    assert r.tg == pytest.approx(12.0, abs=0.05)
    assert site.tg_days == days


def test_site_day_validity_threshold() -> None:
    hpd = c.HOURS_PER_DAY.value
    need = c.TG_DAY_MIN_VALID_H.value
    site = SiteState()
    _run_site(site, range(2 * hpd + 1), lambda h: 3.0 if (h % hpd) < need else None)
    assert [row[1] for row in site.daily] == [need, need]
    assert site.tg_days == 2
    site2 = SiteState()
    _run_site(site2, range(2 * hpd + 1), lambda h: 3.0 if (h % hpd) < need - 1 else None)
    assert site2.tg_days == 0


def test_near_grade_colder_persistence() -> None:
    hpd = c.HOURS_PER_DAY.value
    n = c.NEAR_GRADE_PERSIST_DAYS.value
    site = SiteState()
    r = _run_site(site, range(n * hpd), lambda h: 0.0, tg_entered=10.0)  # n - 1 days closed
    assert not r.near_grade_colder_on
    r = series.site_close_hour(site, n * hpd, 0.0, None, 10.0)  # n-th day closes
    assert r.near_grade_colder_on
    # Unknown T_g leaves the flag as it was.
    r = _run_site(site, range(n * hpd + 1, (n + 1) * hpd + 1), lambda h: 0.0)
    assert r.near_grade_colder_on


def test_site_state_round_trip_and_refusal() -> None:
    site = SiteState()
    _run_site(site, range(30), lambda h: 1.0 / 3.0)
    back = SiteState.from_dict(site.to_dict())
    assert back.last_processed_hour == site.last_processed_hour
    assert back.daily == site.daily
    with pytest.raises(StoreUnreadable):
        SiteState.from_dict({**site.to_dict(), "schema_version": site.schema_version + 1})
    with pytest.raises(StoreUnreadable):
        SiteState.from_dict({**site.to_dict(), "unexpected": 1})
    with pytest.raises(StoreUnreadable):
        SiteState.from_dict([])


def test_window_range() -> None:
    assert series.window_range([None, None]) is None
    assert series.window_range([1.0, None, 3.5]) == pytest.approx(2.5)


# --- Tolerance bands (Surface §5.9; V22 = W1, W2) -----------------------------------------


def test_v22_w1_dew_point_and_surface_rh_bands() -> None:
    from custom_components.dlabs_hygrisk.core import solver

    for (tol_t, tol_rh), td, rhs in (
        ((0.2, 2.0), (12.717, 14.207), (71.266, 78.522)),
        ((0.6, 5.0), (11.462, 15.378), (65.62, 84.672)),
    ):
        band = solver.dew_point_band(23.0, 55.0, tol_t, tol_rh)
        assert band.low == pytest.approx(td[0], abs=1e-3) and band.high == pytest.approx(td[1], abs=1e-3)
        band = solver.surface_rh_band(23.0, 55.0, lambda a, o, p: 18.0, tol_t, tol_rh)
        assert band.low == pytest.approx(rhs[0], abs=1e-3) and band.high == pytest.approx(rhs[1], abs=1e-3)


@pytest.mark.parametrize(
    ("to", "f", "low", "high"),
    [
        (-5.0, 0.82, 59.5, 74.6),
        (-5.0, 0.70, 72.2, 92.0),
        (5.0, 0.82, 53.1, 66.6),
        (5.0, 0.70, 59.5, 75.9),
        (5.0, 0.50, 72.0, 94.7),
    ],
)
def test_w2_estimated_wall_band(to: float, f: float, low: float, high: float) -> None:
    from custom_components.dlabs_hygrisk.core import solver
    from custom_components.dlabs_hygrisk.core.surface import t_f

    band = solver.surface_rh_band(21.0, 50.0, lambda a, o, p: t_f(21.0 + a, to + o, f), 0.6, 5.0)
    assert band.low == pytest.approx(low, abs=0.1) and band.high == pytest.approx(high, abs=0.1)


def test_tolerance_bands_none_outside_magnus() -> None:
    from custom_components.dlabs_hygrisk.core import solver

    hi = c.MAGNUS_T_MAX_C.value
    assert solver.dew_point_band(hi, 50.0, 0.6, 5.0).low is None
    assert solver.surface_rh_band(20.0, 50.0, lambda a, o, p: hi + 1, 0.6, 5.0).high is None


# --- recompute_from_history (Math §M.13) and record_surface_reading (§5.5.2, §P) -----------


def _engine_hours(params, n: int, ti: float = 25.0, rh: float = 92.0, **kw):
    from custom_components.dlabs_hygrisk.core import psychro, state
    from custom_components.dlabs_hygrisk.core.series import HourInputs, advance_hour

    st_ = state.CoreSpaceState()
    e = psychro.vapor_pressure(ti, rh)
    for h in range(n):
        advance_hour(st_, HourInputs(hour=h, air_valid=True, ti=ti, e=e, **kw), params)
    return st_


def test_recompute_reapplies_class_and_clears_params_changed() -> None:
    from dataclasses import replace

    from custom_components.dlabs_hygrisk.core import state, vtt
    from custom_components.dlabs_hygrisk.core.series import HourInputs, SpaceParams, advance_hour, recompute
    from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

    p = SpaceParams(SpaceConfig("room", "none", "no"), vtt.SENSITIVE)
    st_ = _engine_hours(p, 48)
    st_.flag_state["params_changed"] = True
    rows = [dict(r) for r in st_.ring]
    p_vs = replace(p, cls=vtt.VERY_SENSITIVE)
    res = recompute(st_, p_vs, None, None, current_hour=48)
    # Oracle: a fresh engine on the stored (rounded) rows with the new class.
    ref = state.CoreSpaceState()
    for r in rows:
        advance_hour(ref, HourInputs(hour=r["hour"], air_valid=True, ti=r["ti"], e=r["e"]), p_vs)
    assert res.hours_replayed == 48 and res.after["L"] == ref.get_series("L").m
    assert res.after["L"] > res.before["L"]  # very sensitive grows faster
    assert "params_changed" not in st_.flag_state and st_.first_hour == 0
    again = recompute(st_, p_vs, None, None, current_hour=48)
    assert again.after == res.after  # idempotent on the stored ring


def test_recompute_empty_ring_starts_at_current_hour() -> None:
    from custom_components.dlabs_hygrisk.core import state, vtt
    from custom_components.dlabs_hygrisk.core.series import SpaceParams, recompute
    from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

    st_ = state.CoreSpaceState()
    res = recompute(st_, SpaceParams(SpaceConfig("attic"), vtt.VERY_SENSITIVE), None, None, current_hour=7)
    assert res.hours_replayed == 0 and st_.first_hour == 7 and res.after == {"L": 0.0, "E": 0.0, "C": 0.0}


def test_spot_readings_calibrate_after_three_days_only_in_exterior_rooms() -> None:
    from custom_components.dlabs_hygrisk.core import vtt
    from custom_components.dlabs_hygrisk.core.series import SpaceParams, record_spot_reading
    from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

    hpd = c.HOURS_PER_DAY.value
    ext = SpaceParams(SpaceConfig("room", "none", "yes"), vtt.SENSITIVE, design_f=0.7, outdoor_configured=True)
    st_ = _engine_hours(ext, 3 * hpd, ti=20.0, rh=50.0, to=0.0)
    out = record_spot_reading(st_, ext, 15.0, H * 1, "contact")
    assert out.status == "ok" and out.qualified and out.f is None  # one reading changes nothing
    assert out.surface_rh is not None and out.band.low < out.surface_rh < out.band.high
    record_spot_reading(st_, ext, 15.0, H * (hpd + 1), "contact")
    assert st_.calibrated_f_record == {}
    out = record_spot_reading(st_, ext, 14.0, H * (2 * hpd + 1), "infrared")
    assert out.qualifying_count == 3 and out.f == pytest.approx(0.75)
    assert st_.calibrated_f_record["route"] == "spot"
    assert record_spot_reading(st_, ext, 15.0, H * (10 * hpd), "contact").status == "not_in_ring"
    # A ground-coupled room with exterior_surface = yes: spot check only, never calibrates (D-05).
    slab = SpaceParams(SpaceConfig("room", "slab", "yes"), vtt.SENSITIVE, outdoor_configured=True)
    st2 = _engine_hours(slab, 3 * hpd, ti=20.0, rh=50.0, to=0.0)
    for d in range(3):
        out = record_spot_reading(st2, slab, 15.0, H * (d * hpd + 1), "contact")
        assert not out.qualified
    assert st2.calibrated_f_record == {}


def test_spot_readings_implausible_f_is_rejected_and_flagged() -> None:
    from custom_components.dlabs_hygrisk.core import vtt
    from custom_components.dlabs_hygrisk.core.series import SpaceParams, record_spot_reading
    from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

    hpd = c.HOURS_PER_DAY.value
    ext = SpaceParams(SpaceConfig("room", "none", "yes"), vtt.SENSITIVE, design_f=0.7, outdoor_configured=True)
    st_ = _engine_hours(ext, 3 * hpd, ti=20.0, rh=50.0, to=0.0)
    for d in range(3):
        record_spot_reading(st_, ext, 25.0, H * (d * hpd + 1), "contact")  # f = 1.25 > 1
    assert st_.calibrated_f_record == {} and st_.flag_state["calibration_implausible"]


def test_warmup_hours_count_as_approximate_in_every_stepped_series() -> None:
    from custom_components.dlabs_hygrisk.core import psychro, state, vtt
    from custom_components.dlabs_hygrisk.core.series import HourInputs, SpaceParams, advance_hour
    from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

    p = SpaceParams(SpaceConfig("room", "none", "no"), vtt.SENSITIVE)
    st_ = state.CoreSpaceState()
    e = psychro.vapor_pressure(20.0, 60.0)
    r = None
    for h in range(3):
        r = advance_hour(st_, HourInputs(hour=h, air_valid=True, ti=20.0, e=e, approximate=h < 2), p)
    assert st_.get_series("L").approximate_hours == 2 and st_.get_series("E").approximate_hours == 2
    assert st_.get_series("C").approximate_hours == 0  # an interior room has no C
    assert "HISTORY_APPROXIMATE" in r.flags
