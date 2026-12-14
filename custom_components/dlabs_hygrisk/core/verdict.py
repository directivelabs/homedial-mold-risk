"""Bands, verdict and confidence (spec Math §M.10; D-04, D-12; canonical §B, §C, §J).

- Bands on the interior scale [R2a-42, R2b-17]: low ≤ 1 < watch ≤ 2 < elevated ≤ 3 < high.
  The optional shifted scheme moves each edge up by one index [R2a-42].
- Band names are never compared as strings; ``band_rank`` uses their order.
- The verdict receives only this hour's E and C (``glue_verdict_inputs``): a stored M from
  earlier hours is never passed, and a partial, collapsed or paused C is passed as None.
- No hysteresis. NEAR_BOUNDARY is a reason qualifier only.
- Confidence follows canonical §C with SO-8 approved (CR-1 data-quality drop); sensor
  tolerance never feeds confidence (SO-8 (b)).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from . import const as c
from .surface import SpaceConfig

BANDS = ("low", "watch", "elevated", "high")
E_METHODS = ("measured", "calibrated", "design", "room_air")
C_STATUS = ("full", "partial", "collapsed", "paused", "unavailable")


def band_rank(b: str) -> int:
    return BANDS.index(b)


def _edges(shifted: bool) -> tuple[float, float, float]:
    d = c.BAND_SHIFT_NON_INTERIOR.value if shifted else 0.0
    return (
        c.BAND_EDGE_LOW_WATCH.value + d,
        c.BAND_EDGE_WATCH_ELEVATED.value + d,
        c.BAND_EDGE_ELEVATED_HIGH.value + d,
    )


def band(m: float | None, shifted: bool = False) -> str | None:
    """Band of an index value; M exactly on an edge belongs to the lower band."""
    if m is None:
        return None
    for name, edge in zip(BANDS, _edges(shifted), strict=False):
        if m <= edge:
            return name
    return BANDS[-1]


def near_boundary(m: float | None, shifted: bool = False) -> bool:
    """|M − edge| < 0.5 for an active-scheme edge (strict: M 1.5 off, 1.6 on) [R2a-13]."""
    if m is None:
        return False
    return any(abs(m - edge) < c.NEAR_BOUNDARY_BAND.value for edge in _edges(shifted))


@dataclass(frozen=True)
class SpaceKind:
    """Canonical §B kind table."""

    path: str  # room / bracket
    attic: bool
    ground_coupled: bool


def space_kind(cfg: SpaceConfig) -> SpaceKind:
    room_like = cfg.is_room_like and cfg.ground_contact == "none"
    return SpaceKind("room" if room_like else "bracket", cfg.space_type == "attic", cfg.is_ground_coupled)


def glue_verdict_inputs(
    m_e_stored: float | None,
    e_method_this_hour: str | None,
    m_c_stored: float | None,
    c_status: str,
) -> tuple[float | None, float | None]:
    """Canonical §B glue contract: M_E only if E had a valid method this hour; M_C only if C
    was computed this hour from a FULL bound and not collapsed."""
    if c_status not in C_STATUS:
        raise ValueError(f"unknown C status {c_status!r}")
    m_e = m_e_stored if e_method_this_hour in E_METHODS else None
    m_c = m_c_stored if c_status == "full" else None
    return m_e, m_c


class Reason(StrEnum):
    """``mold_risk.reason`` keys (canonical §J)."""

    MEASURED_SURFACE = "measured_surface"
    CALIBRATED_ESTIMATE = "calibrated_estimate"
    DESIGN_ESTIMATE = "design_estimate"
    INTERIOR_ROOM_AIR = "interior_room_air"
    OUTDOOR_NOT_COLDER_ROOM_AIR = "outdoor_not_colder_room_air"
    BRACKET_AGREE = "bracket_agree"
    BRACKET_BOUNDED = "bracket_bounded"
    BRACKET_AT_LEAST = "bracket_at_least"
    BRACKET_UNCERTAIN = "bracket_uncertain"
    ATTIC_NEEDS_PROBE = "attic_needs_probe"
    GROUND_NEEDS_PROBE = "ground_needs_probe"  # defensive rule; not emitted by the current rules
    NOT_VALID = "not_valid"  # translation set only: mold_risk is unavailable when air is invalid


@dataclass(frozen=True)
class Verdict:
    state: str  # low / watch / elevated / high / uncertain / unavailable
    qualifier: str | None  # at_least / bounded / None
    band_source: str | None  # measured / calibrated / design / room_air / bracket
    reason: Reason


def verdict(
    m_l: float | None,
    m_e: float | None,
    m_c: float | None,
    probe_valid: bool,
    e_method: str | None,
    kind: SpaceKind,
    shifted: bool = False,
    interior_room: bool = False,
) -> Verdict:
    """D-04 verdict as implemented by Math §M.10 with the unreachable rule-3 branch removed.

    ``m_e`` and ``m_c`` must come from ``glue_verdict_inputs``. ``interior_room`` picks the
    room-air reason key (interior vs exterior-surface room in a To ≥ Ti hour)."""
    if m_l is None:
        return Verdict("unavailable", None, None, Reason.NOT_VALID)
    if probe_valid and m_e is not None:
        return Verdict(band(m_e, shifted), None, "measured", Reason.MEASURED_SURFACE)
    if kind.path == "room" and m_e is not None:
        reason = {
            "calibrated": Reason.CALIBRATED_ESTIMATE,
            "design": Reason.DESIGN_ESTIMATE,
            "room_air": Reason.INTERIOR_ROOM_AIR if interior_room else Reason.OUTDOOR_NOT_COLDER_ROOM_AIR,
            "measured": Reason.MEASURED_SURFACE,
        }[e_method]
        return Verdict(band(m_e, shifted), None, e_method, reason)
    bl, bc = band(m_l, shifted), band(m_c, shifted)
    watch = band_rank("watch")
    if bc is None:
        if band_rank(bl) >= watch:
            v, q, r = bl, "at_least", Reason.BRACKET_AT_LEAST
        else:
            v, q, r = "uncertain", None, Reason.BRACKET_UNCERTAIN
    elif bl == bc:
        if bl == "low":
            v, q, r = bl, "bounded", Reason.BRACKET_BOUNDED
        else:
            v, q, r = bl, None, Reason.BRACKET_AGREE
    elif band_rank(bl) >= watch:
        v, q, r = bl, "at_least", Reason.BRACKET_AT_LEAST
    else:
        v, q, r = "uncertain", None, Reason.BRACKET_UNCERTAIN
    if kind.attic and not probe_valid and v == "low":
        v, q, r = "uncertain", None, Reason.ATTIC_NEEDS_PROBE  # [R4b-30]
    if kind.ground_coupled and not probe_valid and bc is None and v == "low":
        v, q, r = "uncertain", None, Reason.GROUND_NEEDS_PROBE  # [R2a-45] defensive
    return Verdict(v, q, "bracket", r)


# --- Confidence (canonical §C; Surface §5.10) -------------------------------------------------

CONFIDENCE = ("none", "low", "medium", "high")
# Codes that always drop; the INPUT_* members of the set drop only via preferred_input_fallback.
_ALWAYS_DROP = frozenset(code for code in c.CONFIDENCE_DROP_SET.value if not code.startswith("INPUT_"))


def confidence(
    air_valid: bool,
    band_source: str | None,
    outdoor_not_colder: bool,
    hours_since_first: int | None,
    coverage_pct: float | None,
    active_codes: Iterable[str],
    preferred_input_fallback: bool,
) -> str:
    """Step 1 method cap; step 2 history (high needs ≥ 720 h since first_hour and ≥ 90 %
    coverage); step 3 data quality, CR-1 (SO-8 approved): drop one level once, never below
    low, for SENSOR_RANGE, HISTORY_BROKEN or EQUIPMENT_HEAT, or for INPUT_STALE / INPUT_FROZEN /
    INPUT_INVALID on the preferred surface input (probe or outdoor) when it caused a fallback.
    Never for HISTORY_SHORT or DATA_GAPS. Sensor tolerance is not an input (SO-8 (b))."""
    if not air_valid:
        return "none"
    if band_source == "measured":
        cap = "high"
    elif band_source == "calibrated" or (band_source == "room_air" and not outdoor_not_colder):
        cap = "medium"
    else:  # design, room_air in a To ≥ Ti hour, bracket, garage without probe
        cap = "low"
    if cap == "high":
        enough_time = hours_since_first is not None and hours_since_first >= c.HIGH_CONF_MIN_H.value
        enough_cov = coverage_pct is not None and coverage_pct >= c.COVERAGE_MIN_PCT.value
        if not (enough_time and enough_cov):
            cap = "medium"
    if _ALWAYS_DROP & set(active_codes) or preferred_input_fallback:
        cap = CONFIDENCE[max(CONFIDENCE.index("low"), CONFIDENCE.index(cap) - 1)]
    return cap
