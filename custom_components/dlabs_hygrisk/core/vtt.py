"""VTT mold index in the ANSI/ASHRAE 160-2009 Addendum e form (spec Math §M.4, D-01).

Equations (all PROVEN from the primary source; claim IDs in docs/EVIDENCE_LOG.md):
- V1 RHcrit: cubic up to 20 °C (VS/S) or 7 °C (MR/R), then the 80 / 85 % plateau
  [ASH-E-03, ASH-E-05]. Implemented literally, including the dip below 80 % between about
  15.3 and 19.4 °C and the small steps at the plateau joins. Do not "fix" either.
- V2 ln f = ln 168 - 0.68 ln Ts - 13.9 ln RHs + 0.14 W + 66.02, f in hours [ASH-E-06].
  Always in log form, float64; exp(±66.02) is never evaluated on its own [R7-37].
  No SQ term exists in the ASHRAE form.
- V3 Mmax = A + B·x - C·x², x = (RHcrit - RHs) / (RHcrit - 100) [ASH-E-08].
- V4 k1 by class and M < 1 / M ≥ 1 [ASH-E-06, ASH-E-11]; V5 k2 [ASH-E-07].
- V6 growth hour: M += k1·k2 / f, using M of the previous hour (INFERRED) [ASH-E-01].
- V7 decline hour: M += k3 · r(τ), τ = 1-based count of valid unfavorable hours
  [ASH-E-09]; gaps and held hours do not advance τ (D-11 design, INFERRED).
- V8 growth if and only if Ts > 0 °C and RHs > RHcrit; otherwise decline [ASH-E-03, ASH-E-09].
- V9 M(0) = 0, floor 0 [ASH-E-01]; ceiling 6 from the scale [R2a-02] (INFERRED).

Range handling (canonical §E; SO-2 approved): Ts ≤ 0 °C is a decline hour with no e_w()
or ln call; Ts > 50 °C is a held hour; air outside the Magnus range gives e = None and the
hour is held (or declines when Ts ≤ 0). M is never clipped to Mmax: a favorable hour with
M ≥ Mmax leaves M unchanged and resets τ.

This module covers one surface series step. L / E / C composition and the C envelope live
in core/series.py. Standard library only; never reads the clock.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import StrEnum

from . import const as c
from .psychro import is_finite_number, surface_rh


@dataclass(frozen=True)
class SensitivityClass:
    """One ASHRAE material sensitivity class [ASH-E-11, ASH-E-12]."""

    key: str
    k1_m_lt_1: float
    k1_m_ge_1: float
    w: int
    a: float
    b: float
    c: float
    rhcrit_plateau_pct: float
    rhcrit_poly_max_c: float


VERY_SENSITIVE = SensitivityClass(
    "very_sensitive",
    c.VS_K1_M_LT_1.value,
    c.VS_K1_M_GE_1.value,
    c.VS_W.value,
    c.VS_A.value,
    c.VS_B.value,
    c.VS_C.value,
    c.RHCRIT_PLATEAU_VS_S_PCT.value,
    c.RHCRIT_POLY_MAX_VS_S_C.value,
)
SENSITIVE = SensitivityClass(
    "sensitive",
    c.S_K1_M_LT_1.value,
    c.S_K1_M_GE_1.value,
    c.S_W.value,
    c.S_A.value,
    c.S_B.value,
    c.S_C.value,
    c.RHCRIT_PLATEAU_VS_S_PCT.value,
    c.RHCRIT_POLY_MAX_VS_S_C.value,
)
MEDIUM_RESISTANT = SensitivityClass(
    "medium_resistant",
    c.MR_K1_M_LT_1.value,
    c.MR_K1_M_GE_1.value,
    c.MR_W.value,
    c.MR_A.value,
    c.MR_B.value,
    c.MR_C.value,
    c.RHCRIT_PLATEAU_MR_R_PCT.value,
    c.RHCRIT_POLY_MAX_MR_R_C.value,
)
RESISTANT = SensitivityClass(
    "resistant",
    c.R_K1_M_LT_1.value,
    c.R_K1_M_GE_1.value,
    c.R_W.value,
    c.R_A.value,
    c.R_B.value,
    c.R_C.value,
    c.RHCRIT_PLATEAU_MR_R_PCT.value,
    c.RHCRIT_POLY_MAX_MR_R_C.value,
)
CLASSES: dict[str, SensitivityClass] = {
    cls.key: cls for cls in (VERY_SENSITIVE, SENSITIVE, MEDIUM_RESISTANT, RESISTANT)
}


class StepOutcome(StrEnum):
    """What one closed hour did to a series."""

    GROWTH = "growth"
    DECLINE = "decline"
    HELD_HOT = "held_hot"  # Ts > 50 °C (DP); out_of_range_hot
    HELD_AIR_OUT_OF_RANGE = "held_air_out_of_range"  # e None (air outside Magnus); out_of_range_air
    PAUSED_GAP = "paused_gap"  # invalid hour: no growth, no decline, τ frozen (D-11)


@dataclass
class SeriesState:
    """State of one index series (L, E or C); field names follow canonical §H."""

    m: float = c.M_INITIAL.value
    tau: int = 0  # consecutive valid unfavorable hours since the last favorable hour
    valid_hours: int = 0
    growth_hours: int = 0
    held_hours: int = 0
    paused_hours: int = 0
    hours_by_method: dict[str, int] = field(default_factory=dict)  # E only
    approximate_hours: int = 0


def rh_crit(ts_c: float, cls: SensitivityClass) -> float:
    """Critical surface RH, % (V1) [ASH-E-03, ASH-E-05]. Defined only for Ts > 0 °C."""
    if ts_c <= cls.rhcrit_poly_max_c:
        return ((c.RHCRIT_C3.value * ts_c + c.RHCRIT_C2.value) * ts_c + c.RHCRIT_C1.value) * ts_c + (c.RHCRIT_C0.value)
    return cls.rhcrit_plateau_pct


def log_f_growth(ts_c: float, rhs_pct: float, w: int) -> float:
    """ln of the growth-time denominator f, hours (V2) [ASH-E-06]. Needs Ts > 0, RHs > 0."""
    return (
        math.log(c.VTT_B0_H.value)
        + c.VTT_B1.value * math.log(ts_c)
        + c.VTT_B2.value * math.log(rhs_pct)
        + c.VTT_W_COEFF.value * w
        + c.VTT_B3.value
    )


def m_max(ts_c: float, rhs_pct: float, cls: SensitivityClass) -> float:
    """Mmax = A + B·x - C·x² (V3) [ASH-E-08], with the RHcrit - 100 division guard (DP)."""
    rc = rh_crit(ts_c, cls)
    denom = rc - 100
    if denom > -c.RHCRIT_DIV_GUARD.value:  # noqa: SIM108 (keeps the guard's reason inline)
        x = 1.0  # RHcrit ≈ 100 (Ts → 0): growth there is effectively 0 anyway
    else:
        x = (rc - rhs_pct) / denom
    return cls.a + cls.b * x + c.MMAX_C_SIGN.value * cls.c * x * x


def k1(m: float, cls: SensitivityClass) -> float:
    """k1 for the current M (V4) [ASH-E-06, ASH-E-11]."""
    return cls.k1_m_lt_1 if m < c.K1_SWITCH_M.value else cls.k1_m_ge_1


def k2(m: float, mmax: float) -> float:
    """k2 = max(1 - exp(2.3 (M - Mmax)), 0) (V5) [ASH-E-07]."""
    return max(1 - math.exp(c.VTT_K2_COEFF.value * (m - mmax)), 0.0)


def is_favorable(ts_c: float, rhs_pct: float, cls: SensitivityClass) -> bool:
    """Growth branch iff Ts > 0 °C and RHs > RHcrit (V8). RHs = RHcrit exactly declines."""
    if ts_c <= c.GROWTH_MIN_TS_C.value:
        return False  # ln Ts is never evaluated at or below 0 °C
    return rhs_pct > rh_crit(ts_c, cls)


def growth_increment(m: float, ts_c: float, rhs_pct: float, cls: SensitivityClass) -> float:
    """One favorable hour: ΔM = k1·k2 / f = exp(ln(k1·k2) - ln f) (V6). 0 when k2 = 0."""
    kk = k1(m, cls) * k2(m, m_max(ts_c, rhs_pct, cls))
    if kk <= 0:
        return 0.0
    return math.exp(math.log(kk) - log_f_growth(ts_c, rhs_pct, cls.w))


def decline_rate(tau: int, k3: float) -> float:
    """Per-hour decline for the τ-th valid unfavorable hour (V7) [ASH-E-09]."""
    if tau <= c.DECLINE_T1_H.value:
        base = c.DECLINE_RATE_0_6H.value
    elif tau <= c.DECLINE_T2_H.value:
        base = c.DECLINE_RATE_6_24H.value
    else:
        base = c.DECLINE_RATE_AFTER_24H.value
    return k3 * base


def decline_step(s: SeriesState, k3: float) -> StepOutcome:
    """One valid unfavorable hour: τ += 1, M += k3·r(τ), floor 0 [ASH-E-09, ASH-E-01]."""
    s.valid_hours += 1
    s.tau += 1
    s.m = max(s.m + decline_rate(s.tau, k3), c.M_MIN.value)
    return StepOutcome.DECLINE


def step_surface(
    s: SeriesState,
    ts_c: float | None,
    rhs_pct: float | None,
    cls: SensitivityClass,
    k3: float,
) -> StepOutcome:
    """Advance one closed UTC hour from a surface temperature and a surface RH.

    - Ts None / NaN / ±inf → paused (gap; M and τ unchanged).
    - Ts > 50 °C (including above +60 °C) → held (no growth, no decline, τ frozen).
    - Ts ≤ 0 °C (any value, including below -45 °C) → decline; RHs is not needed.
    - 0 < Ts ≤ 50 with RHs missing → paused.
    - Otherwise growth if favorable (V8), else decline.
    """
    if not is_finite_number(ts_c):
        s.paused_hours += 1
        return StepOutcome.PAUSED_GAP
    if ts_c > c.HOLD_ABOVE_TS_C.value:
        s.held_hours += 1
        return StepOutcome.HELD_HOT
    if ts_c <= c.GROWTH_MIN_TS_C.value:
        return decline_step(s, k3)
    if not is_finite_number(rhs_pct):
        s.paused_hours += 1
        return StepOutcome.PAUSED_GAP
    if is_favorable(ts_c, rhs_pct, cls):
        s.valid_hours += 1
        s.growth_hours += 1
        s.m = min(s.m + growth_increment(s.m, ts_c, rhs_pct, cls), c.M_SCALE_MAX.value)
        s.tau = 0
        return StepOutcome.GROWTH
    return decline_step(s, k3)


def step_from_e(
    s: SeriesState,
    ts_c: float | None,
    e_hpa: float | None,
    cls: SensitivityClass,
    k3: float,
    air_valid: bool = True,
) -> StepOutcome:
    """Advance one closed hour from a surface temperature and the hourly air vapor pressure.

    Used for the L and E series (spec Math §M.4 pseudo-code ``step_from_e``):
    - air not valid or Ts None → paused (gap);
    - Ts > 50 °C → held; Ts ≤ 0 °C → decline (no e needed) [ASH-E-09];
    - e None (air T valid but outside the Magnus range) → held (canonical §E);
    - otherwise RHs = 100·e / e_w(Ts), clamped at 100 (P5), then the hourly step.
    """
    if not air_valid or not is_finite_number(ts_c):
        s.paused_hours += 1
        return StepOutcome.PAUSED_GAP
    if ts_c > c.HOLD_ABOVE_TS_C.value or ts_c <= c.GROWTH_MIN_TS_C.value:
        return step_surface(s, ts_c, None, cls, k3)
    if e_hpa is None:
        s.held_hours += 1
        return StepOutcome.HELD_AIR_OUT_OF_RANGE
    if not is_finite_number(e_hpa):
        s.paused_hours += 1
        return StepOutcome.PAUSED_GAP
    rhs, _ = surface_rh(e_hpa, ts_c)
    return step_surface(s, ts_c, rhs, cls, k3)
