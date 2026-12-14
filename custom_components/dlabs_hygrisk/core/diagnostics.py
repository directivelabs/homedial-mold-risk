"""Diagnostics (spec Math §M.12; D-11, D-13). None of these feeds the verdict.

- Hours above RHcrit over the 720-hour ring, for E and C (no threshold: none in research).
- 30-day mean surface RH: the superseded ASHRAE 160-2009 criterion (a), disabled by
  default, shown "applicable" only for a 30-day mean Ts of 5-40 °C [R2a-16].
- Wood EMC, Hailwood-Horrobin with FPL coefficients [R5-02]; unavailable above 95 % RH
  [R5-03]. Input: a probe at the probe's temperature, otherwise air, never the C series.
- Data coverage and the longest gap over the ring (DATA_GAPS, HISTORY_BROKEN).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import fmean

from . import const as c
from .psychro import is_finite_number
from .vtt import SensitivityClass, rh_crit


def wood_emc_pct(t_c: float, rh_pct: float) -> float:
    """EMC (% moisture content) = (1800/W)·[Kh/(1 − Kh) + (K1Kh + 2K1K2K²h²)/(1 + K1Kh + K1K2K²h²)]."""
    h = rh_pct / 100
    t = t_c
    w = c.EMC_W0.value + c.EMC_W1.value * t + c.EMC_W2.value * t * t
    k = c.EMC_K0.value + c.EMC_K1T.value * t + c.EMC_K2T.value * t * t
    k1 = c.EMC_K10.value + c.EMC_K11.value * t + c.EMC_K12.value * t * t
    k2 = c.EMC_K20.value + c.EMC_K21.value * t + c.EMC_K22.value * t * t
    kh = k * h
    return (c.EMC_SCALE.value / w) * (
        kh / (1 - kh) + (k1 * kh + c.EMC_TERM2_FACTOR.value * k1 * k2 * kh * kh) / (1 + k1 * kh + k1 * k2 * kh * kh)
    )


def wood_emc_checked(t_c: float | None, rh_pct: float | None) -> float | None:
    """EMC, or None when inputs are missing or RH is above the Table 4-2 range (95 %)."""
    if not (is_finite_number(t_c) and is_finite_number(rh_pct)):
        return None
    if not 0 <= rh_pct <= c.EMC_MAX_RH_PCT.value:
        return None
    return wood_emc_pct(t_c, rh_pct)


def hours_above_rhcrit(rows: Sequence[tuple[float, float] | None], cls: SensitivityClass) -> int:
    """E: ring rows (Ts, RHs) with Ts > 0 and RHs > RHcrit(Ts); invalid rows (None) never count.
    INFERRED: Johansson's cumulative-time method [R2b-25] with the ASHRAE RHcrit [ASH-E-03]."""
    return sum(1 for r in rows if r is not None and r[0] > c.GROWTH_MIN_TS_C.value and r[1] > rh_crit(r[0], cls))


def hours_c_favorable(c_fav_bits: Sequence[bool | None]) -> int:
    """C: count of ring rows whose c_fav bit is set (any candidate favorable)."""
    return sum(1 for b in c_fav_bits if b)


@dataclass(frozen=True)
class MeanSurfaceRh:
    mean_rhs: float
    mean_ts: float
    applies: bool


def mean_surface_rh_30d(rows: Sequence[tuple[float, float] | None]) -> MeanSurfaceRh | None:
    """Mean of hourly (Ts, RHs) over valid ring rows (superseded design criterion, display only)."""
    valid = [r for r in rows if r is not None]
    if not valid:
        return None
    mt = fmean(r[0] for r in valid)
    return MeanSurfaceRh(
        mean_rhs=fmean(r[1] for r in valid),
        mean_ts=mt,
        applies=c.MEAN_RHS_APPLIES_MIN_C.value <= mt <= c.MEAN_RHS_APPLIES_MAX_C.value,
    )


@dataclass(frozen=True)
class GapLog:
    coverage_pct: float  # valid hours over the window, %
    longest_gap_h: int

    @property
    def data_gaps(self) -> bool:
        """DATA_GAPS: coverage < 90 % (exactly 90 % → off)."""
        return self.coverage_pct < c.COVERAGE_MIN_PCT.value

    @property
    def history_broken(self) -> bool:
        """HISTORY_BROKEN: a gap longer than 72 h (exactly 72 h → off)."""
        return self.longest_gap_h > c.HISTORY_BROKEN_GAP_H.value


def gap_log(valid_bits: Sequence[bool], window_h: int = c.RING_HOURS.value) -> GapLog:
    """Coverage and longest run of invalid hours over the last ``window_h`` clock hours.

    ``valid_bits`` lists the processed clock hours, oldest first; held hours count as valid
    (canonical §C step 2, P-S10). Hours missing from a short history count as gaps only
    once they have elapsed (the caller passes elapsed hours only).
    """
    bits = list(valid_bits)[-window_h:]
    if not bits:
        return GapLog(0.0, 0)
    longest = run = 0
    for b in bits:
        run = 0 if b else run + 1
        longest = max(longest, run)
    return GapLog(100 * sum(bits) / len(bits), longest)
