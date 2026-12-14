"""Reference vectors for the model core (Test T2; spec Math §M.14).

Three checks per vector:
1. tests/core/reference_impl.py recomputes the committed value in vectors.json exactly
   (the port is faithful; expected values come only from re-running the reference).
2. core/ reproduces it within the printed precision.
3. core/ agrees with the reference at full float precision (chained, unrounded values).

Session 1 covers the psychrometric and single-surface VTT vectors. The C envelope, solver,
aggregation, verdict and surface vectors are exercised when those modules are built.
"""

from __future__ import annotations

import math

import mpmath
import pytest
import reference_impl as ref

from custom_components.dlabs_hygrisk.core import const, psychro, vtt

from .vector_data import VECTORS, assert_close

VS = vtt.VERY_SENSITIVE
MR = vtt.MEDIUM_RESISTANT
K3 = const.K3_DEFAULT.value
CORE_SUBSET = ref.model_core_vectors()


def _walk(recomputed, committed, path=""):
    for k, v in recomputed.items():
        if isinstance(v, dict):
            yield from _walk(v, committed[k], f"{path}/{k}")
        else:
            yield f"{path}/{k}", v, committed[k]


@pytest.mark.parametrize("vid", sorted(CORE_SUBSET))
def test_reference_port_reproduces_committed_vectors(vid: str) -> None:
    for path, got, want in _walk(CORE_SUBSET[vid], VECTORS[vid]):
        assert got == want, f"{vid}{path}: reference_impl {got!r} != vectors.json {want!r}"


def run_constant(ts, rhs, cls, hours, k3=K3, record=()):
    s = vtt.SeriesState()
    rec, first = {}, {}
    for h in range(1, hours + 1):
        vtt.step_surface(s, ts, rhs, cls, k3)
        for thr in (1.0, 2.0, 3.0):
            if thr not in first and s.m >= thr:
                first[thr] = h
        if h in record:
            rec[h] = s.m
    return s, rec, first


# --- Psychrometrics -------------------------------------------------------------------


def test_v01_vapor_pressure_and_dew_point() -> None:
    e = psychro.vapor_pressure(23.0, 55.0)
    assert repr(e) == VECTORS["V01"]["e_hPa_full"]
    assert e == ref.vapour_pressure(23.0, 55.0)
    assert_close(e, VECTORS["V01"]["e_hPa"])
    assert_close(psychro.dew_point(e), VECTORS["V01"]["Td_C"])


def test_v02_surface_rh_chained() -> None:
    e = psychro.vapor_pressure(23.0, 55.0)  # chained, never the rounded 15.414
    for ts, want in VECTORS["V02"].items():
        rhs, cond = psychro.surface_rh(e, float(ts))
        assert not cond
        assert rhs == ref.surface_rh(e, float(ts))[0]
        assert_close(rhs, want)


def test_tv_psy_1_saturation_pressure_vs_mpmath() -> None:
    assert psychro.e_w(0.0) == 6.112
    for i in range(0, 1051):
        t = -45.0 + i * 0.1
        mp = ref.e_w_mp(t)
        assert abs(psychro.e_w(t) - float(mp)) <= 1e-12 * float(mp)


def test_tv_psy_2_dew_point_round_trip() -> None:
    for i in range(0, 1051):
        t = -45.0 + i * 0.1
        assert abs(psychro.dew_point_raw(psychro.e_w(t)) - t) <= 1e-9


def test_tv_psy_4_frost_point_v27() -> None:
    """Frost display (P2, verified from WMO-No. 8 Annex 4.B [WMO8-01]): V27 frost rows."""
    for key, want in VECTORS["V27"]["frost"].items():
        if not isinstance(want, dict):
            continue  # condensation-binary rows: tested with the surface entities
        ti, rh = (float(x) for x in key.split("/"))
        e = psychro.vapor_pressure(ti, rh)
        assert_close(psychro.dew_point(e), want["Td"])
        assert_close(psychro.frost_point(e), want["Tfrost"])
        assert psychro.frost_point(e) == ref.frost_point_from_e(e)
    assert const.MAGNUS_E0_ICE_HPA.label == "PROVEN"


def test_frost_point_display_range_and_raw_inversion() -> None:
    """P2 range [WMO8-02]: the display frost point exists only for -65 to 0 °C; the raw
    inversion (used by the condensation test, like dew_point_raw) has no range check."""
    lo, hi = const.MAGNUS_ICE_T_MIN_C.value, const.MAGNUS_ICE_T_MAX_C.value
    for t in (lo, -30.0, -1.88, hi):
        e = psychro.e_i(t)
        assert abs(psychro.frost_point(e) - t) <= 1e-9
        assert psychro.frost_point_raw(e) == psychro.frost_point(e)
    for t in (lo - 1.0, hi + 0.5):
        e = psychro.e_i(t)
        assert psychro.frost_point(e) is None
        assert abs(psychro.frost_point_raw(e) - t) <= 1e-9
    assert psychro.frost_point(0.0) is None and psychro.frost_point_raw(-1.0) is None
    assert ref.frost_point_from_e(psychro.e_i(-10.0)) == psychro.frost_point(psychro.e_i(-10.0))


# --- VTT --------------------------------------------------------------------------------


def test_v04_rhcrit() -> None:
    for t, want in VECTORS["V04"]["VS_S"].items():
        for cls in (vtt.VERY_SENSITIVE, vtt.SENSITIVE):
            assert_close(vtt.rh_crit(float(t), cls), want)
    for t, want in VECTORS["V04"]["MR_R"].items():
        for cls in (vtt.MEDIUM_RESISTANT, vtt.RESISTANT):
            assert_close(vtt.rh_crit(float(t), cls), want)
    # Do NOT assert 80.0 at 15 °C: the literal cubic gives 80.039 (dip, not a defect).
    assert vtt.rh_crit(15.0, VS) != 80.0


def test_v05_mmax() -> None:
    for key, rows in VECTORS["V05"].items():
        cls = vtt.CLASSES[key]
        assert_close(vtt.m_max(20.0, 100.0, cls), rows["RH100_T20"])
        assert_close(vtt.m_max(20.0, 90.0, cls), rows["RH90_T20"])
        assert_close(vtt.m_max(5.0, 90.0, cls), rows["RH90_T5"])


@pytest.mark.parametrize(
    ("ts", "rh", "w"),
    [
        (23.0, 85.0, 0),
        (20.0, 97.0, 0),
        (14.0, 97.0, 0),
        (20.0, 100.0, 0),
        (5.0, 100.0, 0),
        (1.0, 100.0, 0),
        (20.0, 97.0, 1),
    ],
)
def test_v06_growth_denominator(ts: float, rh: float, w: int) -> None:
    f = math.exp(vtt.log_f_growth(ts, rh, w))
    key = f"{ts}/{rh}" + ("_W1" if w else "")
    assert_close(f, VECTORS["V06"][key])
    mp = ref.f_growth_mp(ts, rh, w)
    assert abs(f - float(mp)) <= 1e-10 * float(mp)


def test_v06_w_factor_and_max_increment() -> None:
    ratio = math.exp(vtt.log_f_growth(20.0, 97.0, 1) - vtt.log_f_growth(20.0, 97.0, 0))
    assert_close(ratio, VECTORS["V06"]["exp(0.14)"])
    f50 = math.exp(vtt.log_f_growth(50.0, 100.0, 0))
    assert_close(f50, VECTORS["V06"]["f(50,100)"])
    assert_close(VS.k1_m_ge_1 / f50, VECTORS["V06"]["max_increment_per_h_VS"])
    assert mpmath.almosteq(mpmath.mpf(f50), ref.f_growth_mp(50.0, 100.0, 0), rel_eps=1e-10)


def test_v07_constant_run_vs_20c_97() -> None:
    want = VECTORS["V07"]
    s, rec, first = run_constant(20.0, 97.0, VS, 24 * 365, record=(24, 168, 720, 2160, 8760))
    assert (first[1.0], first[2.0], first[3.0]) == (want["hours_to_M1"], want["hours_to_M2"], want["hours_to_M3"])
    for h, m in rec.items():
        assert_close(m, want[f"M_at_{h}h"])
    assert_close(vtt.m_max(20.0, 97.0, VS), want["Mmax"])
    assert s.m == ref.run_constant(20.0, 97.0, "very_sensitive", 24 * 365)[0].m


def test_v08_constant_run_vs_23c_85() -> None:
    want = VECTORS["V08"]
    _, rec, first = run_constant(23.0, 85.0, VS, 24 * 365, record=(720, 2160, 8760))
    assert first[1.0] == want["hours_to_M1"]
    assert_close(first[1.0] / 24, want["days_to_M1"])
    for h, m in rec.items():
        assert_close(m, want[f"M_at_{h}h"])
    assert_close(vtt.m_max(23.0, 85.0, VS), want["Mmax"])


@pytest.mark.parametrize("cls_key", sorted(vtt.CLASSES))
def test_v09_class_comparison(cls_key: str) -> None:
    want = VECTORS["V09"][cls_key]
    cls = vtt.CLASSES[cls_key]
    _, rec, first = run_constant(22.0, 90.0, cls, 24 * 365, record=(720, 2160, 4320, 8760))
    assert first.get(1.0) == want["hours_to_M1"]
    assert first.get(3.0) == want["hours_to_M3"]
    for h, m in rec.items():
        assert_close(m, want[f"M_at_{h}h"])
    assert_close(vtt.m_max(22.0, 90.0, cls), want["Mmax"])


@pytest.mark.parametrize("k3", [0.1, 1.0])
def test_v10_wet_dry_cycle(k3: float) -> None:
    want = VECTORS["V10"][str(k3)]
    s, first = vtt.SeriesState(), {}
    for h in range(1, 150 * 24 + 1):
        ts, rhs = (25.0, 98.0) if (h - 1) % 24 < 16 else (15.0, 73.0)
        vtt.step_surface(s, ts, rhs, VS, k3)
        for thr in (1.0, 3.0):
            if thr not in first and s.m >= thr:
                first[thr] = h
    assert_close(first[1.0] / 24, want["day_M1"])
    assert_close(first[3.0] / 24, want["day_M3"])
    assert_close(s.m, want["M_day150"])


@pytest.mark.parametrize("k3", [0.1, 1.0])
def test_v11_decline_sequence(k3: float) -> None:
    want = VECTORS["V11"][str(k3)]
    s = vtt.SeriesState(m=2.0)
    for h in range(1, 49):
        assert vtt.step_surface(s, 20.0, 50.0, VS, k3) is vtt.StepOutcome.DECLINE
        if str(h) in want:
            assert_close(s.m, want[str(h)])
    assert s.tau == 48


def test_v12_edge_cases() -> None:
    want = VECTORS["V12"]
    O = vtt.StepOutcome

    def one(ts, rhs, m=1.5, tau=0):
        s = vtt.SeriesState(m=m, tau=tau)
        return vtt.step_surface(s, ts, rhs, VS, 0.1), s

    o, s = one(0.0, 100.0)
    assert [o, round(s.m, 7)] == want["Ts=0.0,RH=100"]
    o, s = one(-5.0, 100.0)
    assert [o, round(s.m, 7)] == want["Ts=-5,RH=100"]
    o, s = one(-46.0, None)
    assert [o, round(s.m, 7)] == want["Ts=-46"]
    o, s = one(1e-9, 100.0)
    assert [o, round(s.m, 7)] == want["Ts=1e-9,RH=100"]
    o, s = one(None, None, tau=3)
    assert [o, round(s.m, 7), s.tau] == want["gap(None)"]
    o, s = one(50.5, 100.0)
    assert [o, round(s.m, 7)] == want["Ts=50.5,RH=100"]
    o, s = one(float("nan"), 50.0)
    assert [o, round(s.m, 7)] == want["Ts=NaN"]
    o, s = one(20.0, 50.0, m=0.0, tau=30)
    assert [o, s.m] == want["M=0 decline floor"]
    o, s = one(20.0, 100.0, m=5.999)
    assert [o, round(s.m, 7)] == want["near cap 20C/100"]
    o, s = one(20.0, 90.0, m=5.4, tau=4)
    assert [o, round(s.m, 7), s.tau] == want["M>Mmax favourable"]
    rhs, cond = psychro.surface_rh(psychro.vapor_pressure(20.0, 50.0), 5.0)
    assert [round(rhs, 3), cond] == want["RHs clamp 20C/50% air at Ts 5"]
    assert_close(vtt.m_max(1e-13, 100.0, VS), want["RHcrit-100 guard Ts=1e-13"])

    s = vtt.SeriesState(m=1.5)
    assert [vtt.step_from_e(s, 65.0, None, VS, 0.1), s.m, s.held_hours] == want["L: air 65 C (e None)"]
    s = vtt.SeriesState(m=1.5)
    assert [vtt.step_from_e(s, -50.0, None, VS, 0.1), round(s.m, 7)] == want["L: air -50 C (e None)"]
    s = vtt.SeriesState(m=1.5)
    o = vtt.step_from_e(s, 40.0, None, VS, 0.1)
    assert [o, s.m] == want["E: probe 40 C, air out of Magnus (e None)"]
    assert o is O.HELD_AIR_OUT_OF_RANGE
    s = vtt.SeriesState(m=1.5, tau=3)
    o = vtt.step_from_e(s, 20.0, 15.0, VS, 0.1, air_valid=False)
    assert [o, s.m, s.tau] == want["air invalid"]


def test_v25_range_handling_single_surface() -> None:
    """Canonical §E (SO-2): To -50 °C is used as is; a probe at 70 °C is held; Ts -50 declines.
    (The C-envelope rows of V25 are tested with core/series.py.)"""
    want = VECTORS["V25"]
    ts = -50.0 + 0.70 * (20.0 - -50.0)  # f model, outdoor -50 °C: no Magnus check on To
    assert_close(ts, want["To-50_Ti20_f0.70_Ts"])
    s = vtt.SeriesState(m=1.0)
    assert vtt.step_surface(s, ts, None, VS, 0.1) == want["E_outcome"]
    assert round(s.m, 7) == want["E_M"]
    s = vtt.SeriesState(m=1.0)
    assert vtt.step_surface(s, 70.0, None, VS, 0.1) == want["probe70_outcome"]
    assert (s.m, s.held_hours) == (want["probe70_M"], want["probe70_held_hours"])
    s = vtt.SeriesState(m=1.0)
    assert vtt.step_surface(s, -50.0, None, VS, 0.1) == want["Ts-50_outcome"]


def test_v41_m_above_mmax_is_held_while_favorable() -> None:
    want = VECTORS["V41"]
    s = vtt.SeriesState()
    for _ in range(2000):
        vtt.step_surface(s, 20.0, 97.0, VS, 0.1)
    assert_close(s.m, want["M_after_wet"])
    assert_close(vtt.m_max(20.0, 85.0, VS), want["Mmax_moderate"])
    assert_close(vtt.rh_crit(20.0, VS), want["RHcrit_20C"])
    for h in range(1, 2001):
        assert vtt.step_surface(s, 20.0, 85.0, VS, 0.1) is vtt.StepOutcome.GROWTH
        if str(h) in want["M_during_moderate"]:
            assert round(s.m, 7) == want["M_during_moderate"][str(h)]
    for _ in range(720):
        vtt.step_surface(s, 20.0, 70.0, VS, 0.1)
    assert_close(s.m, want["M_after_720h_dry"])


@pytest.mark.parametrize("rh", [85.0, 90.0, 95.0, 100.0])
def test_v50_hours_to_m1(rh: float) -> None:
    s, h = vtt.SeriesState(), 0
    while s.m < 1.0:
        vtt.step_surface(s, 20.0, rh, VS, K3)
        h += 1
    assert h == VECTORS["V50"][str(rh)]
