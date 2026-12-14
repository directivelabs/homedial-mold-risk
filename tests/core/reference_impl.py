"""Independent reference implementation of the Hygrisk model core (tests only).

Provenance: a port of the model-core part of the project's normative reference
``vtt_reference.py`` (revision 0.6, spec v0.2 Part B), restricted to the psychrometrics
and the single-surface VTT step that session 1 implements. Per ledger C-50 it holds no
first-site literal: the docs/examples site cross-checks (EX01-EX03) are not ported, and
their values live only in ``docs/examples/example_vectors.json``.

Independence: this file never imports ``custom_components``. It is written from the
equations (ASH-E-01 to ASH-E-11, R3-30 / R7-18), keeps the reference's own structure
and names, and adds an ``mpmath`` 50-digit evaluation of the saturation pressure and the
growth denominator (Test T2: TV-PSY-1, V06).

Constants carry the same citations as ``core/const.py``; claim IDs resolve in
``docs/EVIDENCE_LOG.md``.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

import mpmath

# --- Psychrometrics [R3-30, R7-18] WMO-No. 8 (2023) Annex 4.B; PROVEN (secondary) -------
MAGNUS_E0_HPA = 6.112
MAGNUS_A_WATER = 17.62
MAGNUS_B_WATER = 243.12
MAGNUS_A_ICE = 22.46  # [R3-30, WMO8-01] over ice, frost display only
MAGNUS_B_ICE = 272.62
MAGNUS_E0_ICE_HPA = 6.112  # [WMO8-01] (O-30 closed)
MAGNUS_T_MIN_C = -45.0
MAGNUS_T_MAX_C = 60.0

# --- VTT, ASHRAE 160-2009 Addendum e (2016); PROVEN (primary) ----------------------
VTT_B0_H = 168.0  # [ASH-E-06] Eq. 6-4a
VTT_B1 = -0.68
VTT_B2 = -13.9
VTT_B3 = 66.02
VTT_W_COEFF = 0.14  # [ASH-E-06] +0.14 W; no SQ term
VTT_K2_COEFF = 2.3  # [ASH-E-07] Eq. 6-5
RHCRIT_C3 = -0.00267  # [ASH-E-03, ASH-E-05] Eq. 6-2a / 6-3a
RHCRIT_C2 = 0.160
RHCRIT_C1 = -3.13
RHCRIT_C0 = 100.0
DECLINE_RATE_0_6H = -0.00133  # [ASH-E-09] Eq. 6-7
DECLINE_RATE_6_24H = 0.0
DECLINE_RATE_AFTER_24H = -0.000667
DECLINE_T1_H = 6
DECLINE_T2_H = 24
K3_DEFAULT = 0.1  # [ASH-E-10]
GROWTH_MIN_T_C = 0.0  # [ASH-E-03, ASH-E-09]
M_MIN = 0.0  # [ASH-E-01]
M_SCALE_MAX = 6.0  # [R2a-02] INFERRED
M_INITIAL = 0.0  # [ASH-E-01]
HOLD_ABOVE_TS_C = 50.0  # DP (D-08) [R1-17, R2b-06]
RHCRIT_DIV_GUARD = 1e-12  # DP (D-01)

# °F form of RHcrit, Eq. 6-2b [ASH-E-04]; test only (EG-2 / V20).
RHCRIT_F_COEFFS = (0.0004578, 0.09333, 6.306, 221.21)
RHCRIT_C_COEFFS = (0.00267, 0.160, 3.13, 100.0)


@dataclass(frozen=True)
class SensitivityClass:
    key: str
    k1_below_1: float
    k1_from_1: float
    a: float
    b: float
    c: float
    rh_min: float
    t_poly_max_c: float
    w: int


# [ASH-E-11] Table 6.1.2 p. 3; plateaus and branch limits [ASH-E-03, ASH-E-05].
CLASSES = {
    "very_sensitive": SensitivityClass("very_sensitive", 1.0, 2.0, 1.0, 7.0, 2.0, 80.0, 20.0, 0),
    "sensitive": SensitivityClass("sensitive", 0.578, 0.386, 0.3, 6.0, 1.0, 80.0, 20.0, 1),
    "medium_resistant": SensitivityClass("medium_resistant", 0.072, 0.097, 0.0, 5.0, 1.5, 85.0, 7.0, 1),
    "resistant": SensitivityClass("resistant", 0.033, 0.014, 0.0, 3.0, 1.0, 85.0, 7.0, 1),
}


def _finite(x) -> bool:
    return x is not None and isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def in_magnus_range(t_c: float) -> bool:
    return MAGNUS_T_MIN_C <= t_c <= MAGNUS_T_MAX_C


def e_w(t_c: float) -> float:
    return MAGNUS_E0_HPA * math.exp(MAGNUS_A_WATER * t_c / (MAGNUS_B_WATER + t_c))


def vapour_pressure(t_c: float, rh_pct: float) -> float:
    return rh_pct / 100.0 * e_w(t_c)


def dew_point_from_e(e_hpa: float):
    if not _finite(e_hpa) or e_hpa <= 0.0:
        return None
    g = math.log(e_hpa / MAGNUS_E0_HPA)
    return MAGNUS_B_WATER * g / (MAGNUS_A_WATER - g)


def frost_point_from_e(e_hpa: float):
    if not _finite(e_hpa) or e_hpa <= 0.0:
        return None
    g = math.log(e_hpa / MAGNUS_E0_ICE_HPA)
    return MAGNUS_B_ICE * g / (MAGNUS_A_ICE - g)


def surface_rh(e_hpa: float, ts_c: float) -> tuple[float, bool]:
    raw = 100.0 * e_hpa / e_w(ts_c)
    if raw >= 100.0:
        return 100.0, True
    return raw, False


def rh_crit(ts_c: float, cls: SensitivityClass) -> float:
    if ts_c <= cls.t_poly_max_c:
        t = ts_c
        return ((RHCRIT_C3 * t + RHCRIT_C2) * t + RHCRIT_C1) * t + RHCRIT_C0
    return cls.rh_min


def log_f_growth(ts_c: float, rhs_pct: float, w: int = 0) -> float:
    return math.log(VTT_B0_H) + VTT_B1 * math.log(ts_c) + VTT_B2 * math.log(rhs_pct) + VTT_W_COEFF * w + VTT_B3


def f_growth_hours(ts_c: float, rhs_pct: float, w: int = 0) -> float:
    return math.exp(log_f_growth(ts_c, rhs_pct, w))


def m_max(ts_c: float, rhs_pct: float, cls: SensitivityClass) -> float:
    rc = rh_crit(ts_c, cls)
    denom = rc - 100.0
    x = 1.0 if denom > -RHCRIT_DIV_GUARD else (rc - rhs_pct) / denom
    return cls.a + cls.b * x - cls.c * x * x


def k1(m: float, cls: SensitivityClass) -> float:
    return cls.k1_below_1 if m < 1.0 else cls.k1_from_1


def k2(m: float, mmax: float) -> float:
    return max(1.0 - math.exp(VTT_K2_COEFF * (m - mmax)), 0.0)


def is_favourable(ts_c: float, rhs_pct: float, cls: SensitivityClass) -> bool:
    if ts_c <= GROWTH_MIN_T_C:
        return False
    return rhs_pct > rh_crit(ts_c, cls)


def growth_increment(m: float, ts_c: float, rhs_pct: float, cls: SensitivityClass) -> float:
    mm = m_max(ts_c, rhs_pct, cls)
    kk = k1(m, cls) * k2(m, mm)
    if kk <= 0.0:
        return 0.0
    return math.exp(math.log(kk) - log_f_growth(ts_c, rhs_pct, cls.w))


def decline_rate(hours_unfavourable: int, k3: float) -> float:
    if hours_unfavourable <= DECLINE_T1_H:
        base = DECLINE_RATE_0_6H
    elif hours_unfavourable <= DECLINE_T2_H:
        base = DECLINE_RATE_6_24H
    else:
        base = DECLINE_RATE_AFTER_24H
    return k3 * base


@dataclass
class SeriesState:
    m: float = M_INITIAL
    hours_unfav: int = 0
    valid_hours: int = 0
    growth_hours: int = 0
    held_hours: int = 0
    paused_hours: int = 0


def step_hour(s: SeriesState, ts_c, rhs_pct, cls: SensitivityClass, k3: float) -> str:
    if not _finite(ts_c):
        s.paused_hours += 1
        return "paused_gap"
    if ts_c > HOLD_ABOVE_TS_C:
        s.held_hours += 1
        return "held_hot"
    if ts_c <= GROWTH_MIN_T_C:
        s.valid_hours += 1
        s.hours_unfav += 1
        s.m = max(s.m + decline_rate(s.hours_unfav, k3), M_MIN)
        return "decline"
    if not _finite(rhs_pct):
        s.paused_hours += 1
        return "paused_gap"
    s.valid_hours += 1
    if is_favourable(ts_c, rhs_pct, cls):
        s.m = min(s.m + growth_increment(s.m, ts_c, rhs_pct, cls), M_SCALE_MAX)
        s.hours_unfav = 0
        s.growth_hours += 1
        return "growth"
    s.hours_unfav += 1
    s.m = max(s.m + decline_rate(s.hours_unfav, k3), M_MIN)
    return "decline"


def step_from_e(s: SeriesState, ts_c, e_hpa, cls: SensitivityClass, k3: float, air_valid: bool = True) -> str:
    if not air_valid or not _finite(ts_c):
        s.paused_hours += 1
        return "paused_gap"
    if ts_c > HOLD_ABOVE_TS_C or ts_c <= GROWTH_MIN_T_C:
        return step_hour(s, ts_c, None, cls, k3)
    if e_hpa is None:
        s.held_hours += 1
        return "held_air_out_of_range"
    rhs, _ = surface_rh(e_hpa, ts_c)
    return step_hour(s, ts_c, rhs, cls, k3)


def run_constant(ts, rhs, cls_key, hours, k3=K3_DEFAULT, record=()):
    cls = CLASSES[cls_key]
    s = SeriesState()
    rec, first = {}, {}
    for h in range(1, hours + 1):
        step_hour(s, ts, rhs, cls, k3)
        for thr in (1.0, 2.0, 3.0):
            if thr not in first and s.m >= thr:
                first[thr] = h
        if h in record:
            rec[h] = s.m
    return s, rec, first


def r3(x):
    return None if x is None else round(x + 0.0, 3)


# --- mpmath, 50 digits (Test T2) ----------------------------------------------------
mpmath.mp.dps = 50


def e_w_mp(t_c) -> mpmath.mpf:
    t = mpmath.mpf(str(t_c))
    return mpmath.mpf("6.112") * mpmath.exp(mpmath.mpf("17.62") * t / (mpmath.mpf("243.12") + t))


def f_growth_mp(ts_c, rhs_pct, w: int) -> mpmath.mpf:
    ts, rh = mpmath.mpf(str(ts_c)), mpmath.mpf(str(rhs_pct))
    return mpmath.mpf(168) * mpmath.exp(
        mpmath.mpf("-0.68") * mpmath.log(ts)
        + mpmath.mpf("-13.9") * mpmath.log(rh)
        + mpmath.mpf("0.14") * w
        + mpmath.mpf("66.02")
    )


# --- Model-core vectors (session 1 subset of the normative set) -----------------------


def rhcrit_form_ranking(grid) -> list[tuple[float, tuple, tuple]]:
    """V20 / EG-2: all 64 sign patterns of Eq. 6-2a [ASH-E-03] vs Eq. 6-2b [ASH-E-04]."""

    def poly(co, sg, t):
        return sg[0] * co[0] * t**3 + sg[1] * co[1] * t**2 + sg[2] * co[2] * t + co[3]

    res = []
    for sc in itertools.product((1, -1), repeat=3):
        for sf in itertools.product((1, -1), repeat=3):
            err = max(abs(poly(RHCRIT_C_COEFFS, sc, t) - poly(RHCRIT_F_COEFFS, sf, t * 1.8 + 32.0)) for t in grid)
            res.append((err, sc, sf))
    res.sort()
    return res


def rhcrit_f_form(t_f: float) -> float:
    """Eq. 6-2b with the (-, +, -) pattern, °F in, % out [ASH-E-04]."""
    a, b, c, d = RHCRIT_F_COEFFS
    return -a * t_f**3 + b * t_f**2 - c * t_f + d


def model_core_vectors() -> dict[str, dict]:
    """Recompute the model-core vectors exactly as the normative reference does."""
    vs, mr = CLASSES["very_sensitive"], CLASSES["medium_resistant"]
    out: dict[str, dict] = {}

    e = vapour_pressure(23.0, 55.0)
    out["V01"] = {"e_hPa": r3(e), "e_hPa_full": repr(e), "Td_C": r3(dew_point_from_e(e))}
    out["V02"] = {str(t): r3(surface_rh(e, t)[0]) for t in (21, 20, 19, 18, 17, 16, 15)}

    pts = [0, 1, 5, 7, 10, 13, 15, 17, 20, 25]
    out["V04"] = {
        "VS_S": {str(t): r3(rh_crit(t, vs)) for t in pts},
        "MR_R": {str(t): r3(rh_crit(t, mr)) for t in pts},
    }
    out["V05"] = {
        k: {
            "RH100_T20": r3(m_max(20.0, 100.0, c)),
            "RH90_T20": r3(m_max(20.0, 90.0, c)),
            "RH90_T5": r3(m_max(5.0, 90.0, c)),
        }
        for k, c in CLASSES.items()
    }
    fpts = [(23.0, 85.0), (20.0, 97.0), (14.0, 97.0), (20.0, 100.0), (5.0, 100.0), (1.0, 100.0)]
    out["V06"] = {
        **{f"{t}/{rh}": r3(f_growth_hours(t, rh)) for t, rh in fpts},
        "20.0/97.0_W1": r3(f_growth_hours(20.0, 97.0, 1)),
        "exp(0.14)": round(math.exp(0.14), 5),
        "f(50,100)": r3(f_growth_hours(50.0, 100.0)),
        "max_increment_per_h_VS": round(2.0 / f_growth_hours(50.0, 100.0), 5),
    }

    _, rec, first = run_constant(20.0, 97.0, "very_sensitive", 24 * 365, record=(24, 168, 720, 2160, 8760))
    out["V07"] = {
        "hours_to_M1": first.get(1.0),
        "hours_to_M2": first.get(2.0),
        "hours_to_M3": first.get(3.0),
        **{f"M_at_{h}h": r3(m) for h, m in rec.items()},
        "Mmax": r3(m_max(20.0, 97.0, vs)),
    }
    _, rec, first = run_constant(23.0, 85.0, "very_sensitive", 24 * 365, record=(720, 2160, 8760))
    out["V08"] = {
        "hours_to_M1": first.get(1.0),
        "days_to_M1": r3(first[1.0] / 24.0),
        **{f"M_at_{h}h": r3(m) for h, m in rec.items()},
        "Mmax": r3(m_max(23.0, 85.0, vs)),
    }
    comp = {}
    for k in CLASSES:
        _, rec, first = run_constant(22.0, 90.0, k, 24 * 365, record=(720, 2160, 4320, 8760))
        comp[k] = {
            "hours_to_M1": first.get(1.0),
            "hours_to_M3": first.get(3.0),
            **{f"M_at_{h}h": r3(m) for h, m in rec.items()},
            "Mmax": r3(m_max(22.0, 90.0, CLASSES[k])),
        }
    out["V09"] = comp

    cyc = {}
    for k3 in (0.1, 1.0):
        sst, first = SeriesState(), {}
        for h in range(1, 150 * 24 + 1):
            ts, rhs = (25.0, 98.0) if (h - 1) % 24 < 16 else (15.0, 73.0)
            step_hour(sst, ts, rhs, vs, k3)
            for thr in (1.0, 3.0):
                if thr not in first and sst.m >= thr:
                    first[thr] = h
        cyc[str(k3)] = {
            "day_M1": r3(first[1.0] / 24.0),
            "day_M3": r3(first[3.0] / 24.0),
            "M_day150": r3(sst.m),
        }
    out["V10"] = cyc

    dec = {}
    for k3 in (0.1, 1.0):
        sst, traj = SeriesState(m=2.0), {}
        for h in range(1, 49):
            step_hour(sst, 20.0, 50.0, vs, k3)
            if h in (1, 6, 7, 24, 25, 48):
                traj[str(h)] = round(sst.m, 7)
        dec[str(k3)] = traj
    out["V11"] = dec

    edges: dict[str, object] = {}
    sst = SeriesState(m=1.5)
    edges["Ts=0.0,RH=100"] = [step_hour(sst, 0.0, 100.0, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=1.5)
    edges["Ts=-5,RH=100"] = [step_hour(sst, -5.0, 100.0, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=1.5)
    edges["Ts=1e-9,RH=100"] = [step_hour(sst, 1e-9, 100.0, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=1.5, hours_unfav=3)
    edges["gap(None)"] = [step_hour(sst, None, None, vs, 0.1), round(sst.m, 7), sst.hours_unfav]
    sst = SeriesState(m=1.5)
    edges["Ts=50.5,RH=100"] = [step_hour(sst, 50.5, 100.0, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=1.5)
    edges["Ts=-46"] = [step_hour(sst, -46.0, None, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=1.5)
    edges["Ts=NaN"] = [step_hour(sst, float("nan"), 50.0, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=0.0, hours_unfav=30)
    edges["M=0 decline floor"] = [step_hour(sst, 20.0, 50.0, vs, 0.1), sst.m]
    sst = SeriesState(m=5.999)
    edges["near cap 20C/100"] = [step_hour(sst, 20.0, 100.0, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=5.4)
    edges["M>Mmax favourable"] = [step_hour(sst, 20.0, 90.0, vs, 0.1), round(sst.m, 7), sst.hours_unfav]
    rhs, cond = surface_rh(vapour_pressure(20.0, 50.0), 5.0)
    edges["RHs clamp 20C/50% air at Ts 5"] = [r3(rhs), cond]
    edges["RHcrit-100 guard Ts=1e-13"] = r3(m_max(1e-13, 100.0, vs))
    sst = SeriesState(m=1.5)
    edges["L: air 65 C (e None)"] = [step_from_e(sst, 65.0, None, vs, 0.1), sst.m, sst.held_hours]
    sst = SeriesState(m=1.5)
    edges["L: air -50 C (e None)"] = [step_from_e(sst, -50.0, None, vs, 0.1), round(sst.m, 7)]
    sst = SeriesState(m=1.5)
    edges["E: probe 40 C, air out of Magnus (e None)"] = [step_from_e(sst, 40.0, None, vs, 0.1), sst.m]
    sst = SeriesState(m=1.5, hours_unfav=3)
    edges["air invalid"] = [step_from_e(sst, 20.0, 15.0, vs, 0.1, air_valid=False), sst.m, sst.hours_unfav]
    out["V12"] = edges

    coarse = rhcrit_form_ranking([x * 0.5 for x in range(0, 41)])
    fine = rhcrit_form_ranking([x * 0.01 for x in range(0, 2001)])
    out["V20"] = {
        "best_pattern_C": list(coarse[0][1]),
        "best_pattern_F": list(coarse[0][2]),
        "grid_0.5C_41pts_best": round(coarse[0][0], 5),
        "grid_0.5C_41pts_second": r3(coarse[1][0]),
        "grid_0.01C_2001pts_best": round(fine[0][0], 5),
        "grid_0.01C_2001pts_second": r3(fine[1][0]),
        "F_form_at_68F": r3(rhcrit_f_form(68.0)),
        "F_form_at_44.6F": r3(rhcrit_f_form(44.6)),
    }

    # V25: the single-surface rows only (the C-envelope rows belong to core/series.py).
    s1 = SeriesState(m=1.0)
    ts_m50 = -50.0 + 0.70 * (20.0 - -50.0)
    o1 = step_hour(s1, ts_m50, None, vs, 0.1)
    s2 = SeriesState(m=1.0)
    o2 = step_hour(s2, 70.0, None, vs, 0.1)
    s5 = SeriesState(m=1.0)
    o5 = step_hour(s5, -50.0, None, vs, 0.1)
    out["V25"] = {
        "To-50_Ti20_f0.70_Ts": r3(ts_m50),
        "E_outcome": o1,
        "E_M": round(s1.m, 7),
        "probe70_outcome": o2,
        "probe70_M": s2.m,
        "probe70_held_hours": s2.held_hours,
        "Ts-50_outcome": o5,
    }

    # V27 frost rows (TV-PSY-4); air dew point vs frost point, display only.
    frost = {}
    for ti, rh in ((5.0, 60.0), (-5.0, 80.0), (-10.0, 90.0)):
        ee = vapour_pressure(ti, rh)
        frost[f"{ti}/{rh}"] = {"Td": r3(dew_point_from_e(ee)), "Tfrost": r3(frost_point_from_e(ee))}
    out["V27"] = {"frost": frost}

    sst = SeriesState()
    for _ in range(2000):
        step_hour(sst, 20.0, 97.0, vs, 0.1)
    m_wet = sst.m
    traj = {}
    for h in range(1, 2001):
        step_hour(sst, 20.0, 85.0, vs, 0.1)
        if h in (1, 720, 2000):
            traj[str(h)] = round(sst.m, 7)
    for _ in range(720):
        step_hour(sst, 20.0, 70.0, vs, 0.1)
    out["V41"] = {
        "M_after_wet": r3(m_wet),
        "Mmax_moderate": r3(m_max(20.0, 85.0, vs)),
        "RHcrit_20C": r3(rh_crit(20.0, vs)),
        "M_during_moderate": traj,
        "M_after_720h_dry": r3(sst.m),
    }

    out["V44"] = {k: r3(run_constant(25.0, 95.0, k, 24 * 7 * 12)[0].m) for k in CLASSES}

    v50 = {}
    for rh in (85.0, 90.0, 95.0, 100.0):
        sst, h = SeriesState(), 0
        while sst.m < 1.0 and h < 100000:
            step_hour(sst, 20.0, rh, vs, K3_DEFAULT)
            h += 1
        v50[str(rh)] = h
    out["V50"] = v50
    return out


# =============================================================================================
# Verdict truth table (Test T3.5). Written from the precedence list of T3.5, D-04/D-05/D-06/
# D-17 and canonical §B / §L; independent of core/verdict.py and core/surface.py.

REF_BANDS = ("low", "watch", "elevated", "high")
REF_EDGES = (1.0, 2.0, 3.0)  # [R2a-42, R2b-17]; M on an edge belongs to the lower band
REF_SHIFT = 1.0  # non-interior band shift option (D-04; V-10)
ROOM_TYPES_REF = ("room", "bathroom")


def ref_band(m: float, shifted: bool = False) -> str:
    edges = [e + (REF_SHIFT if shifted else 0.0) for e in REF_EDGES]
    for name, edge in zip(REF_BANDS, edges, strict=False):
        if m <= edge:
            return name
    return REF_BANDS[-1]


def ref_rank(b: str) -> int:
    return REF_BANDS.index(b)


@dataclass(frozen=True)
class RefSpace:
    space_type: str
    exterior_surface: str = "no"  # rooms and bathrooms only
    ground_contact: str = "none"  # rooms and bathrooms only
    crawl_type: str | None = None
    attic_type: str | None = None
    room_above: bool = False

    @property
    def room_like(self) -> bool:
        return self.space_type in ROOM_TYPES_REF

    @property
    def interior(self) -> bool:
        return self.room_like and self.exterior_surface == "no" and self.ground_contact == "none"

    @property
    def exterior_surface_room(self) -> bool:
        return self.room_like and self.exterior_surface != "no" and self.ground_contact == "none"

    @property
    def ground_coupled(self) -> bool:
        if self.room_like:
            return self.ground_contact != "none"
        return self.space_type in ("below_grade", "crawl_space", "garage")

    @property
    def room_path(self) -> bool:
        return self.room_like and self.ground_contact == "none"


def ref_spaces() -> list[RefSpace]:
    """Every configuration of the T3.5 dimension list."""
    out = [
        RefSpace(t, ext, gc)
        for t in ROOM_TYPES_REF
        for ext in ("yes", "no", "not_sure")
        for gc in ("none", "below_grade", "slab", "not_sure")
    ]
    out += [
        RefSpace("crawl_space", crawl_type=ct, room_above=ra)
        for ct in ("sealed", "vented", "hybrid", "unknown")
        for ra in (False, True)
    ]
    out += [RefSpace("attic", attic_type=at) for at in ("vented", "unvented", "unknown")]
    out += [RefSpace("below_grade"), RefSpace("garage")]
    return out


@dataclass(frozen=True)
class Availability:
    e_methods: frozenset[str]  # methods E can have this hour (empty: no E)
    c_states: frozenset[str]  # full / partial / collapsed / unavailable


def availability(space: RefSpace, probe_valid: bool, tg: bool, outdoor: str) -> Availability:
    """Which series exist this hour (air valid). ``outdoor`` ∈ {colder, not_colder, absent}.

    E (D-05): a valid probe always gives E = measured. Otherwise only rooms and bathrooms
    with ground contact none have an E: interior → room air; exterior-surface → calibrated
    or design while outdoor is colder, room air when it is not, none without outdoor.
    Ground-coupled rooms, below-grade, crawl, attic and garage: E is probe only.

    C (D-03, D-05, D-06; canonical §B, §L): an interior room has none. An exterior-surface
    room needs outdoor T (full, or collapsed when outdoor is not colder). Ground-coupled
    kinds need T_g; without outdoor they are partial (except a slab room with no exterior
    surface, whose bound uses no outdoor term). The attic bound uses outdoor T only.
    """
    if probe_valid:
        e = frozenset({"measured"})
    elif space.interior:
        e = frozenset({"room_air"})
    elif space.exterior_surface_room:
        e = {
            "colder": frozenset({"calibrated", "design"}),
            "not_colder": frozenset({"room_air"}),
            "absent": frozenset(),
        }[outdoor]
    else:
        e = frozenset()

    if space.interior:
        c = frozenset()
    elif space.exterior_surface_room or space.space_type == "attic":
        c = {
            "colder": frozenset({"full", "collapsed"}),
            "not_colder": frozenset({"full", "collapsed"}),
            "absent": frozenset({"unavailable"}),
        }[outdoor]
    elif not tg:
        c = frozenset({"unavailable"})
    else:
        slab_no_ext = space.room_like and space.ground_contact == "slab" and space.exterior_surface == "no"
        if outdoor == "absent" and not slab_no_ext:
            c = frozenset({"partial", "collapsed"})
        else:
            c = frozenset({"full", "collapsed"})
    return Availability(e, c)


def ref_verdict(
    space: RefSpace,
    m_l: float | None,
    m_e: float | None,
    m_c: float | None,
    probe_valid: bool,
    e_method: str | None,
    shifted: bool = False,
) -> tuple[str, str | None, str | None]:
    """(state, qualifier, band_source) by the T3.5 precedence list, rules 1-7."""
    if m_l is None:
        return ("unavailable", None, None)  # 1
    if probe_valid and m_e is not None:
        return (ref_band(m_e, shifted), None, "measured")  # 2
    if space.room_path and m_e is not None:
        return (ref_band(m_e, shifted), None, e_method)  # 3
    bl = ref_band(m_l, shifted)
    if m_c is None:  # 4
        state, qual = (bl, "at_least") if ref_rank(bl) >= ref_rank("watch") else ("uncertain", None)
    else:  # 5
        bc = ref_band(m_c, shifted)
        if bl == bc:
            state, qual = bl, ("bounded" if bl == "low" else None)
        elif ref_rank(bl) >= ref_rank("watch"):
            state, qual = bl, "at_least"
        else:
            state, qual = "uncertain", None
    if space.space_type == "attic" and not probe_valid and state == "low":  # 6
        state, qual = "uncertain", None
    if space.ground_coupled and not probe_valid and m_c is None and state == "low":  # 7
        state, qual = "uncertain", None
    return (state, qual, "bracket")
