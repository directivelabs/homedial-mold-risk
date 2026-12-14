"""Surface temperature for each space and hour (spec Surface §5; D-05, D-06; canonical §B, §G, §L, §P).

- E ladder: probe > calibrated f > design preset > room air. The outdoor f model
  Ts = To + f·(Ti − To) [R3-04] is used only in exterior-surface rooms and only while
  To < Ti this hour [R8a-15]. Ground-coupled rooms, the below-grade type, crawl spaces,
  attics and garages get E from a fresh probe only.
- C cold bound per space (Surface §5.3.1), clipped to ≤ Ti, with ``cold_bound_source``.
- Ground reference T_g: entered, or learned from ≥ 365 valid days within ≤ 405 elapsed
  days by a one-harmonic fit (no calendar dates) [R3-33].
- Calibrated f: median of qualifying hours (canonical §P).
- Condensation: dew (Ts > 0 °C) or frost (Ts ≤ 0 °C; over-ice Magnus, WMO8-01).
- Thermal regime (display only, canonical §G).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from statistics import fmean, median

from . import const as c
from .psychro import dew_point_raw, frost_point_raw, is_finite_number

SPACE_TYPES = ("room", "bathroom", "below_grade", "crawl_space", "attic", "garage")  # D-14
GROUND_CONTACT = ("none", "below_grade", "slab", "not_sure")  # room / bathroom only
EXTERIOR_SURFACE = ("yes", "no", "not_sure")  # room / bathroom; not_sure behaves as yes


class ColdBoundKind(StrEnum):
    """Internal cold-bound keys (reference ``cold_bound_space``)."""

    ROOM_EXT = "room_ext"
    BELOW_GRADE = "below_grade"
    SLAB_EXT = "slab_ext"
    SLAB_INT = "slab_int"
    CRAWL = "crawl"
    ATTIC = "attic"
    GARAGE = "garage"


class ColdBoundSource(StrEnum):
    """Which candidate set T_cold (attribute ``cold_bound_source``; tie-break in this order)."""

    OUTDOOR = "outdoor"
    OUTDOOR_INERTIA = "outdoor_inertia"
    GROUND_REFERENCE = "ground_reference"
    JOIST_OFFSET = "joist_offset"
    ROOM_ABOVE = "room_above"
    ROOM_AIR = "room_air"


@dataclass(frozen=True)
class SpaceConfig:
    """The configuration facts the core needs about one space."""

    space_type: str
    ground_contact: str = "none"
    exterior_surface: str = "no"

    def __post_init__(self) -> None:
        if self.space_type not in SPACE_TYPES:
            raise ValueError(f"unknown space type {self.space_type!r}")
        if self.is_room_like:
            if self.ground_contact not in GROUND_CONTACT:
                raise ValueError(f"unknown ground contact {self.ground_contact!r}")
            if self.exterior_surface not in EXTERIOR_SURFACE:
                raise ValueError(f"unknown exterior_surface {self.exterior_surface!r}")

    @property
    def is_room_like(self) -> bool:
        return self.space_type in ("room", "bathroom")

    @property
    def is_interior_room(self) -> bool:
        """Room or bathroom with exterior_surface = no AND ground contact = none."""
        return self.is_room_like and self.exterior_surface == "no" and self.ground_contact == "none"

    @property
    def is_exterior_surface_room(self) -> bool:
        """Room or bathroom with exterior_surface ≠ no AND ground contact = none."""
        return self.is_room_like and self.exterior_surface != "no" and self.ground_contact == "none"

    @property
    def is_ground_coupled(self) -> bool:
        """Canonical §B kind table: below-grade type, crawl, garage, and rooms with ground contact."""
        if self.is_room_like:
            return self.ground_contact != "none"
        return self.space_type in ("below_grade", "crawl_space", "garage")

    @property
    def cold_bound_kind(self) -> ColdBoundKind | None:
        """Mapping to the internal cold-bound keys; None where there is no C (interior room)."""
        if self.is_room_like:
            if self.ground_contact in ("below_grade", "not_sure"):
                return ColdBoundKind.BELOW_GRADE
            if self.ground_contact == "slab":
                return ColdBoundKind.SLAB_EXT if self.exterior_surface != "no" else ColdBoundKind.SLAB_INT
            return ColdBoundKind.ROOM_EXT if self.exterior_surface != "no" else None
        return {
            "below_grade": ColdBoundKind.BELOW_GRADE,
            "crawl_space": ColdBoundKind.CRAWL,
            "attic": ColdBoundKind.ATTIC,
            "garage": ColdBoundKind.GARAGE,
        }[self.space_type]

    @property
    def needs_outdoor(self) -> bool:
        """Whether E or C can use outdoor T (NO_OUTDOOR_SOURCE condition)."""
        kind = self.cold_bound_kind
        return kind is not None and kind is not ColdBoundKind.SLAB_INT


# --- Outdoor-coupled surface ------------------------------------------------------------


def to_cold(to_c: float | None, to24_c: float | None) -> float | None:
    """Outdoor cold side for C: min(hourly To, trailing 24-h mean To) [R8a-17] (DP)."""
    if not is_finite_number(to_c):
        return None
    return min(to_c, to24_c) if is_finite_number(to24_c) else to_c


def t_f(t_inside: float, to_c: float, f: float) -> float:
    """Ts = To + f·(T_inside − To) [R3-04]; steady state only [R3-05]."""
    return to_c + f * (t_inside - to_c)


def f_from_cf(cf: float) -> float | None:
    """HA mold_indicator calibration factor to f: f = 1/cf for cf ≥ 1 [R3-09]."""
    if not is_finite_number(cf) or cf < 1:
        return None
    return 1 / cf


def f_plausible(f: float | None) -> bool:
    lo, hi = c.F_RANGE.value
    return is_finite_number(f) and lo < f <= hi


# --- E ladder (Math §M.7) ------------------------------------------------------------------


@dataclass(frozen=True)
class Estimate:
    ts: float | None
    method: str | None  # measured / calibrated / design / room_air; None = no E this hour
    outdoor_not_colder: bool = False
    no_outdoor_source: bool = False


def select_estimate(
    cfg: SpaceConfig,
    ti: float,
    probe_ts: float | None,
    to_c: float | None,
    calibrated_f: float | None,
    design_f: float | None,
) -> Estimate:
    """Best surface estimate for this hour (probe > calibrated f > design preset > room air).

    ``probe_ts`` must already be fresh, unfrozen and plausible (else None). ``to_c`` is the
    hourly mean outdoor T if valid this hour, else None.
    """
    if probe_ts is not None:
        return Estimate(probe_ts, "measured")
    if cfg.is_interior_room:
        return Estimate(ti, "room_air")
    if not cfg.is_exterior_surface_room:
        return Estimate(None, None)  # probe-only space (D-05)
    if to_c is None:
        return Estimate(None, None, no_outdoor_source=True)
    if to_c >= ti:
        return Estimate(ti, "room_air", outdoor_not_colder=True)
    if f_plausible(calibrated_f):
        return Estimate(t_f(ti, to_c, calibrated_f), "calibrated")
    if not f_plausible(design_f):
        raise ValueError("an exterior-surface room needs a design preset f")
    return Estimate(t_f(ti, to_c, design_f), "design")


# --- C cold bound (Surface §5.3.1) ----------------------------------------------------------


@dataclass(frozen=True)
class ColdBound:
    t_cold: float | None
    available: bool  # a FULL bound (verdict may use C)
    partial: bool  # computed without its outdoor term (outdoor missing, T_g present)
    collapsed: bool  # T_cold ≥ Ti: C = L this hour
    source: ColdBoundSource | None
    parts: dict[str, float] = field(default_factory=dict)

    @property
    def computed(self) -> bool:
        """Series C steps this hour (full, partial or collapsed)."""
        return self.t_cold is not None


_GROUND_KINDS = (
    ColdBoundKind.BELOW_GRADE,
    ColdBoundKind.SLAB_EXT,
    ColdBoundKind.SLAB_INT,
    ColdBoundKind.CRAWL,
    ColdBoundKind.GARAGE,
)
_TF_KINDS = (
    ColdBoundKind.ROOM_EXT,
    ColdBoundKind.BELOW_GRADE,
    ColdBoundKind.SLAB_EXT,
    ColdBoundKind.CRAWL,
    ColdBoundKind.GARAGE,
)


def cold_bound(
    kind: ColdBoundKind,
    ti: float,
    tg: float | None,
    to_c: float | None,
    to24_c: float | None = None,
    ti_above: float | None = None,
    f_c: float = c.F_C.value,
    joist_offset_k: float = c.JOIST_OFFSET_K.value,
) -> ColdBound:
    """T_cold for series C. ``ti`` is the space's own air (Ti, T_crawl, T_attic, T_garage)."""
    toc = to_cold(to_c, to24_c)
    inertia = toc is not None and is_finite_number(to24_c) and to24_c < to_c
    outdoor_src = ColdBoundSource.OUTDOOR_INERTIA if inertia else ColdBoundSource.OUTDOOR
    cands: list[tuple[float, ColdBoundSource, str]] = [(ti, ColdBoundSource.ROOM_AIR, "air")]
    if toc is not None and toc < ti and kind in _TF_KINDS:
        cands.append((t_f(ti, toc, f_c), outdoor_src, "T_f"))
    if kind is ColdBoundKind.ATTIC and toc is not None:
        cands.append((toc, outdoor_src, "To_cold"))
    ground = kind in _GROUND_KINDS
    if ground and is_finite_number(tg):
        cands.append((tg, ColdBoundSource.GROUND_REFERENCE, "T_g"))
    if kind is ColdBoundKind.CRAWL:
        if toc is None or toc >= ti:
            cands.append((ti - joist_offset_k, ColdBoundSource.JOIST_OFFSET, "joist"))
        if is_finite_number(ti_above) and ti_above < ti:
            cands.append((ti_above, ColdBoundSource.ROOM_ABOVE, "room_above"))
    parts = {name: v for v, _, name in cands}
    if kind in (ColdBoundKind.ROOM_EXT, ColdBoundKind.ATTIC) and toc is None:
        return ColdBound(None, False, False, False, None, parts)
    if ground and not is_finite_number(tg):
        return ColdBound(None, False, False, False, None, parts)
    tc = min(min(v for v, _, _ in cands), ti)
    collapsed = tc >= ti
    partial = ground and kind is not ColdBoundKind.SLAB_INT and toc is None
    order = list(ColdBoundSource)  # tie-break order; a collapsed hour always reports room_air
    tied = [src for v, src, _ in cands if v == tc]
    source = ColdBoundSource.ROOM_AIR if collapsed else min(tied, key=order.index)
    return ColdBound(tc, not partial and not collapsed, partial, collapsed, source, parts)


# --- Ground reference (Surface §5.4; D-06) ---------------------------------------------------


@dataclass(frozen=True)
class LearnedTg:
    value: float | None
    valid_days: int = 0
    span_days: int = 0
    max_gap_days: int = 0
    plain_mean: float | None = None


def _day_valid(valid_hours: int, mean: float | None) -> bool:
    return mean is not None and valid_hours >= c.TG_DAY_MIN_VALID_H.value


def learned_tg(daily: Sequence[tuple[int, int, float | None]]) -> LearnedTg:
    """Learned T_g from (day_index, valid_hours, mean_or_None) rows, consecutive, newest last.

    Uses the most recent window of ≤ TG_WINDOW_DAYS that holds TG_MIN_VALID_DAYS valid days,
    and returns the mean term of the least-squares fit a + b·cos(ωd) + c·sin(ωd),
    ω = 2π / YEAR_DAYS. INFERRED: Kusuda models the annual cycle as a sinusoid [R3-33]; the
    fit removes the bias a plain mean gets when missing days cluster in one part of the year.
    """
    window = list(daily)[-c.TG_WINDOW_DAYS.value :]
    start = None
    count = 0
    for i in range(len(window) - 1, -1, -1):
        _, vh, m = window[i]
        if _day_valid(vh, m):
            count += 1
            if count == c.TG_MIN_VALID_DAYS.value:
                start = i
                break
    if start is None:
        return LearnedTg(None, valid_days=count)
    span = window[start:]
    gap = run = 0
    for _, vh, m in span:
        if _day_valid(vh, m):
            run = 0
        else:
            run += 1
            gap = max(gap, run)
    pts = [(d, m) for d, vh, m in span if _day_valid(vh, m)]
    w = math.tau / c.YEAR_DAYS.value
    basis = [(1.0, math.cos(w * d), math.sin(w * d)) for d, _ in pts]
    n = len(basis[0])
    a = [[math.fsum(v[r] * v[k] for v in basis) for k in range(n)] for r in range(n)]
    y = [math.fsum(v[r] * m for v, (_, m) in zip(basis, pts, strict=True)) for r in range(n)]
    coef = _solve(a, y)
    return LearnedTg(
        coef[0],
        valid_days=len(pts),
        span_days=len(span),
        max_gap_days=gap,
        plain_mean=fmean(m for _, m in pts),
    )


def _solve(a: list[list[float]], y: list[float]) -> list[float]:
    """Gauss-Jordan elimination for the small normal-equation system."""
    n = len(y)
    for k in range(n):
        piv = a[k][k]
        a[k] = [v / piv for v in a[k]]
        y[k] /= piv
        for r in range(n):
            if r != k:
                fac = a[r][k]
                a[r] = [vr - fac * vk for vr, vk in zip(a[r], a[k], strict=True)]
                y[r] -= fac * y[k]
    return y


def near_grade_colder_today(mean_to_30d: float | None, tg: float | None) -> bool | None:
    """The day's NEAR_GRADE_COLDER test: trailing 30-day mean To < T_g (None if unknown)."""
    if not (is_finite_number(mean_to_30d) and is_finite_number(tg)):
        return None
    return mean_to_30d < tg


def persisted_flag(prev_on: bool, history: Sequence[bool], n: int = c.NEAR_GRADE_PERSIST_DAYS.value) -> bool:
    """Display-only persistence: raise after n consecutive True days, clear after n False."""
    tail = list(history)[-n:]
    if len(tail) < n:
        return prev_on
    if all(tail):
        return True
    if not any(tail):
        return False
    return prev_on


# --- Calibrated f (canonical §P) ---------------------------------------------------------------

CalibrationSample = tuple[int, float, float, float, bool | None]  # (utc_day, ti, to, ts, sun_below)


@dataclass(frozen=True)
class CalibrationResult:
    f: float | None  # the persisted f after this update (kept when no new qualifying value)
    status: str  # updated / kept / none / rejected_implausible
    qualifying_hours: int
    qualifying_days: int
    from_day: int | None = None
    n_hours: int | None = None
    rejected_f: float | None = None


def calibration_update(
    persisted_f: float | None,
    samples: Iterable[CalibrationSample],
    night_only: bool = True,
    min_dt_k: float = c.CALIB_MIN_DT_K.value,
) -> CalibrationResult:
    """New f = median of qualifying hours once they number ≥ CALIB_MIN_HOURS on ≥ CALIB_MIN_DAYS
    distinct UTC days. A qualifying hour has Ti − To ≥ 10 K and, by default, the sun below the
    horizon (all hours if no sun information). The persisted f never expires with the buffer."""
    q: list[tuple[int, float]] = []
    for day, ti, to, ts, night in samples:
        if ti - to < min_dt_k:
            continue
        if night_only and night is False:
            continue
        q.append((day, (ts - to) / (ti - to)))
    days = {d for d, _ in q}
    if len(days) >= c.CALIB_MIN_DAYS.value and len(q) >= c.CALIB_MIN_HOURS.value:
        f = median(v for _, v in q)
        if f_plausible(f):
            return CalibrationResult(f, "updated", len(q), len(days), from_day=max(days), n_hours=len(q))
        return CalibrationResult(persisted_f, "rejected_implausible", len(q), len(days), rejected_f=f)
    return CalibrationResult(persisted_f, "kept" if persisted_f is not None else "none", len(q), len(days))


def spot_calibration(
    readings: Iterable[tuple[int, float, float, float]],
    min_dt_k: float = c.CALIB_MIN_DT_K.value,
) -> float | None:
    """f from ``record_surface_reading`` spot readings (utc_day, ts, ti, to): needs qualifying
    readings (Ti − To ≥ 10 K) on ≥ CALIB_MIN_SPOT_READINGS different UTC days; one reading is
    a spot check only. Median of the qualifying readings (INFERRED, same rule as §P)."""
    q = [(day, (ts - to) / (ti - to)) for day, ts, ti, to in readings if ti - to >= min_dt_k]
    if len({d for d, _ in q}) < c.CALIB_MIN_SPOT_READINGS.value:
        return None
    f = median(v for _, v in q)
    return f if f_plausible(f) else None


# --- Condensation (canonical §L; Math §M.12) ---------------------------------------------------


@dataclass(frozen=True)
class Condensation:
    on: bool
    kind: str  # dew / frost
    point: float | None


def condensation(e_hpa: float, ts_c: float) -> Condensation | None:
    """Ts > 0 °C: on when Ts ≤ Td (over water). Ts ≤ 0 °C: on when Ts ≤ frost point (P2, WMO8-01)."""
    if not (is_finite_number(e_hpa) and is_finite_number(ts_c)) or e_hpa <= 0:
        return None
    if ts_c > c.GROWTH_MIN_TS_C.value:
        td = dew_point_raw(e_hpa)
        return Condensation(ts_c <= td, "dew", td)
    tf = frost_point_raw(e_hpa)
    return Condensation(ts_c <= tf, "frost", tf)


# --- Thermal regime (canonical §G; display only, gates nothing) ---------------------------------


class Regime(StrEnum):
    OUTDOOR_COLDER = "outdoor_colder"
    SIMILAR = "similar"
    OUTDOOR_WARMER = "outdoor_warmer"
    UNKNOWN = "unknown"


def trailing_mean(values: Sequence[float | None]) -> float | None:
    """Mean of the last TO24_WINDOW_H hourly values; needs ≥ TO24_MIN_VALID_H valid ones."""
    vals = [v for v in list(values)[-c.TO24_WINDOW_H.value :] if is_finite_number(v)]
    if len(vals) < c.TO24_MIN_VALID_H.value:
        return None
    return fmean(vals)


def t_ref(qualifying_ti: Sequence[float]) -> float | None:
    """T_ref(h): median of this hour's mean Ti over the qualifying spaces with a valid air hour."""
    vals = [v for v in qualifying_ti if is_finite_number(v)]
    return median(vals) if vals else None


def regime(to24: float | None, tref24: float | None) -> Regime:
    if to24 is None or tref24 is None:
        return Regime.UNKNOWN
    d = to24 - tref24
    band = c.REGIME_SIMILAR_K.value
    if abs(d) < band:
        return Regime.SIMILAR
    return Regime.OUTDOOR_COLDER if d <= -band else Regime.OUTDOOR_WARMER
