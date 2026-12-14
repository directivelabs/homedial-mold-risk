"""Critical surface temperature (spec Math §M.11, D-13).

Given the air vapor pressure e and a material class, find the surface temperature Ts*
where 100·e / e_w(Ts) = RHcrit(Ts). RHcrit depends on Ts, so this is solved by bisection
[ASH-E-03, ASH-E-05]. Across the plateau join RHcrit steps down, so up to three sign
changes can sit within 0.01 K (V47); the solver returns the **warmest** root, the
conservative choice: every surface warmer than it is unfavorable (INFERRED; DP).

Results are a value in °C, or None with a solver reason code. The glue writes the
lower_snake code to the ``reason`` attribute of ``critical_surface_temperature``
(canonical §A2). The dew point is never reported under this name.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from statistics import fmean

from . import const as c
from .psychro import dew_point_raw, e_w, in_magnus_range, is_finite_number, vapor_pressure
from .vtt import SensitivityClass, rh_crit


class SolverReason(StrEnum):
    """Why the critical surface temperature has no value (canonical §A2 keys)."""

    NO_GROWTH_TEMPERATURE = "no_growth_temperature"
    OUT_OF_RANGE = "out_of_range"
    INPUT_INVALID = "input_invalid"


@dataclass(frozen=True)
class SolverResult:
    value: float | None
    reason: SolverReason | None


def critical_surface_temp(e_hpa: float | None, cls: SensitivityClass) -> SolverResult:
    """Warmest surface temperature at which RHs reaches RHcrit for this vapor pressure."""
    if not is_finite_number(e_hpa) or e_hpa <= 0:
        return SolverResult(None, SolverReason.INPUT_INVALID)
    td = dew_point_raw(e_hpa)
    if not in_magnus_range(td):
        return SolverResult(None, SolverReason.OUT_OF_RANGE)

    def g(ts: float) -> float:
        return 100 * e_hpa / e_w(ts) - rh_crit(ts, cls)

    lo = max(td, c.SOLVER_TS_FLOOR_C.value)
    hi = c.MAGNUS_T_MAX_C.value
    if g(lo) < 0:
        return SolverResult(None, SolverReason.NO_GROWTH_TEMPERATURE)
    if g(hi) >= 0:
        return SolverResult(None, SolverReason.OUT_OF_RANGE)
    join = cls.rhcrit_poly_max_c
    if lo < join < hi:
        if 100 * e_hpa / e_w(join) > cls.rhcrit_plateau_pct:
            lo = join  # the warmest root lies on the plateau branch
        else:
            hi = join  # the warmest root lies on the cubic branch
    for _ in range(c.SOLVER_MAX_ITER.value):
        mid = fmean((lo, hi))
        if g(mid) >= 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < c.SOLVER_TOL_K.value:
            break
    return SolverResult(fmean((lo, hi)), None)


@dataclass(frozen=True)
class ToleranceBand:
    low: float | None  # None: some corner has no growth temperature (shown as such)
    high: float | None


def tolerance_band(
    t_air_c: float,
    rh_air_pct: float,
    cls: SensitivityClass,
    tol_t_k: float,
    tol_rh_pct: float,
) -> ToleranceBand:
    """Corner propagation [R7-42] of the sensor tolerance (feeds attributes only, never M).

    Min and max of the four corner solutions at air T ± δT and RH ± δRH. If any corner has
    no root, the low end is None ("no growth temperature"). RH corners are clamped to the
    0-100 plausibility range.
    """
    lo_rh, hi_rh = c.RH_PLAUSIBLE_PCT.value
    values: list[float] = []
    missing = False
    for dt in (-tol_t_k, tol_t_k):
        for dr in (-tol_rh_pct, tol_rh_pct):
            e = vapor_pressure(t_air_c + dt, min(max(rh_air_pct + dr, lo_rh), hi_rh))
            res = critical_surface_temp(e, cls)
            if res.value is None:
                missing = True
            else:
                values.append(res.value)
    if not values:
        return ToleranceBand(None, None)
    return ToleranceBand(None if missing else min(values), max(values))


def _corners(tol: float) -> tuple[float, float]:
    return (-tol, tol)


def dew_point_band(t_air_c: float, rh_air_pct: float, tol_t_k: float, tol_rh_pct: float) -> ToleranceBand:
    """Air dew point at the four corners of air T ± δT and RH ± δRH [R7-42] (attributes only).

    A corner whose air T leaves the Magnus range has no value; the band is None then."""
    lo_rh, hi_rh = c.RH_PLAUSIBLE_PCT.value
    values: list[float] = []
    for dt in _corners(tol_t_k):
        for dr in _corners(tol_rh_pct):
            t = t_air_c + dt
            if not in_magnus_range(t):
                return ToleranceBand(None, None)
            e = vapor_pressure(t, min(max(rh_air_pct + dr, lo_rh), hi_rh))
            td = dew_point_raw(e) if e is not None and e > 0 else None
            if td is None:
                return ToleranceBand(None, None)
            values.append(td)
    return ToleranceBand(min(values), max(values))


def surface_rh_band(
    t_air_c: float,
    rh_air_pct: float,
    ts_at: Callable[[float, float, float], float | None],
    tol_t_k: float,
    tol_rh_pct: float,
) -> ToleranceBand:
    """Surface RH at every corner of Ti ±, RH ±, To ± and probe ± (Surface §5.9) [R7-42].

    ``ts_at(d_air, d_out, d_probe)`` returns the surface temperature for those offsets. The
    band holds the min and max over the corners; a corner outside the Magnus range or without
    a surface temperature makes the band None. Corner bounds, not statistical intervals."""
    lo_rh, hi_rh = c.RH_PLAUSIBLE_PCT.value
    values: list[float] = []
    for dt in _corners(tol_t_k):
        t = t_air_c + dt
        if not in_magnus_range(t):
            return ToleranceBand(None, None)
        for dr in _corners(tol_rh_pct):
            e = vapor_pressure(t, min(max(rh_air_pct + dr, lo_rh), hi_rh))
            for do in _corners(tol_t_k):
                for dp in _corners(tol_t_k):
                    ts = ts_at(dt, do, dp)
                    if e is None or ts is None or not in_magnus_range(ts):
                        return ToleranceBand(None, None)
                    values.append(min(hi_rh, 100 * e / e_w(ts)))
    return ToleranceBand(min(values), max(values))
