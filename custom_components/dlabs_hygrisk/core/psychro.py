"""Psychrometrics (spec Math §M.3, D-08; range handling canonical §E).

- P1 saturation vapor pressure over water (Magnus) [R3-30, R7-18].
- P2 over ice, frost-point display only [R3-30, WMO8-01]; range -65 to 0 °C [WMO8-02].
- P3 vapor pressure from air T and air RH.
- P4 dew point (Magnus inversion) [R7-40].
- P5 surface RH, clamped at 100 with a condensation flag [R3-32, R7-41].

Temperatures are °C, vapor pressure hPa, RH % on 0-100. Air RH and surface RH are kept
apart in every name (``rh_air`` / ``rhs``). The Magnus range is applied only to values
passed to ``e_w()``; it is never applied to outdoor temperature or the ground reference.
No pressure or altitude input exists, and no humidity ratio or enthalpy is computed.

Assumption (P5): the surface vapor pressure equals the room air's. This fails near local
moisture sources and in corners [R9a-27].
"""

from __future__ import annotations

import math

from .const import (
    MAGNUS_A_ICE,
    MAGNUS_A_WATER,
    MAGNUS_B_ICE,
    MAGNUS_B_WATER,
    MAGNUS_E0_HPA,
    MAGNUS_E0_ICE_HPA,
    MAGNUS_ICE_T_MAX_C,
    MAGNUS_ICE_T_MIN_C,
    MAGNUS_T_MAX_C,
    MAGNUS_T_MIN_C,
    RH_PLAUSIBLE_PCT,
)


class MagnusRangeError(ValueError):
    """e_w() was asked for a temperature outside the Magnus validity range."""


def is_finite_number(x: object) -> bool:
    """True for a finite int or float (bool excluded). NaN and ±inf are not numbers here."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def in_magnus_range(t_c: float) -> bool:
    """True when t_c lies in the Magnus validity range [R3-30, R7-18]."""
    return is_finite_number(t_c) and MAGNUS_T_MIN_C.value <= t_c <= MAGNUS_T_MAX_C.value


def e_w(t_c: float) -> float:
    """Saturation vapor pressure over liquid water, hPa (P1) [R3-30, R7-18].

    Raises MagnusRangeError outside -45 to +60 °C: callers decide what an
    out-of-range hour means (canonical §E), the formula never silently extrapolates.
    """
    if not in_magnus_range(t_c):
        raise MagnusRangeError(t_c)
    return MAGNUS_E0_HPA.value * math.exp(MAGNUS_A_WATER.value * t_c / (MAGNUS_B_WATER.value + t_c))


def vapor_pressure(t_air_c: float, rh_air_pct: float) -> float | None:
    """Air vapor pressure e = (RH_air / 100) · e_w(T_air), hPa (P3).

    None when the inputs are not finite, RH is outside 0-100 % (invalid input), or the
    air temperature is outside the Magnus range (canonical §E: e = None, the hour is
    held or declines, never a gap).
    """
    if not is_finite_number(t_air_c) or not is_finite_number(rh_air_pct):
        return None
    lo, hi = RH_PLAUSIBLE_PCT.value
    if not lo <= rh_air_pct <= hi:
        return None
    if not in_magnus_range(t_air_c):
        return None
    return rh_air_pct / 100 * e_w(t_air_c)


def _magnus_inverse(e_hpa: float, e0: float, a: float, b: float) -> float | None:
    if not is_finite_number(e_hpa) or e_hpa <= 0:
        return None
    g = math.log(e_hpa / e0)
    return b * g / (a - g)


def dew_point_raw(e_hpa: float) -> float | None:
    """Algebraic Magnus inversion Td = B·g / (A - g), g = ln(e / E0) (P4) [R7-40].

    None when e ≤ 0 or not finite. No range check: use ``dew_point`` for display.
    """
    return _magnus_inverse(e_hpa, MAGNUS_E0_HPA.value, MAGNUS_A_WATER.value, MAGNUS_B_WATER.value)


def dew_point(e_hpa: float) -> float | None:
    """Air dew point for display (P4): None when e ≤ 0 or Td is outside the Magnus range.

    The Home Assistant core convention Td = -50 for RH 0 is not copied.
    """
    td = dew_point_raw(e_hpa)
    if td is None or not in_magnus_range(td):
        return None
    return td


def e_i(t_c: float) -> float:
    """Saturation vapor pressure over ice (P2), hPa [WMO8-01]. No range check."""
    return MAGNUS_E0_ICE_HPA.value * math.exp(MAGNUS_A_ICE.value * t_c / (MAGNUS_B_ICE.value + t_c))


def frost_point_raw(e_hpa: float) -> float | None:
    """Algebraic over-ice Magnus inversion (P2) [WMO8-01].

    None when e ≤ 0 or not finite. No range check: use ``frost_point`` for display.
    """
    return _magnus_inverse(e_hpa, MAGNUS_E0_ICE_HPA.value, MAGNUS_A_ICE.value, MAGNUS_B_ICE.value)


def frost_point(e_hpa: float) -> float | None:
    """Frost point over ice for display (P2); never feeds the index.

    None when e ≤ 0 or the frost point is outside the over-ice validity range [WMO8-02].
    """
    tf = frost_point_raw(e_hpa)
    if tf is None or not MAGNUS_ICE_T_MIN_C.value <= tf <= MAGNUS_ICE_T_MAX_C.value:
        return None
    return tf


def surface_rh(e_hpa: float, ts_c: float) -> tuple[float, bool]:
    """Surface RH = 100 · e / e_w(Ts) (P5), clamped at 100.

    Returns (rhs, at_or_below_dew_point). Raw RHs ≥ 100 means Ts ≤ Td: rhs = 100 and the
    flag is True. Ts must be inside the Magnus range (raises MagnusRangeError otherwise).
    """
    raw = 100 * e_hpa / e_w(ts_c)
    if raw >= 100:
        return 100.0, True
    return raw, False
