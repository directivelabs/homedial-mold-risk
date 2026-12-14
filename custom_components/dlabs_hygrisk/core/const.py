"""Every number used by Directive Labs Hygrisk, as a labelled ``Param``.

This is the only place numbers live (CLAUDE.md §2.1; spec Math §M.1, canonical §K).
Each ``Param`` carries its value, unit, research claim IDs, source, edition (year),
locator, label and a one-sentence ``why``. Design parameters (label ``DP``) also carry
an allowed range and a decision ID. Claim IDs resolve in ``docs/EVIDENCE_LOG.md``.

Labels:
- ``PROVEN``: taken directly from the cited claim.
- ``INFERRED``: reasoned from the cited claims.
- ``UNMEASURED``: not known.
- ``NIR``: not in research; must be verified before release (any NIR fails the release).
- ``DP``: design parameter; an engineering choice, not evidence.

Standard library only. No Home Assistant imports. Never reads the clock.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

LABELS = ("PROVEN", "INFERRED", "UNMEASURED", "NIR", "DP")


@dataclass(frozen=True)
class Param:
    """One cited number (or tuple of numbers)."""

    value: Any
    unit: str
    claims: tuple[str, ...]
    source: str
    edition: str
    locator: str
    label: str
    why: str
    # DPs only: allowed range (lo, hi) in ``unit``; (v, v) means fixed (not user-settable).
    allowed: tuple[Any, Any] | None = None
    decision: str | None = None


def _fixed(value: Any) -> tuple[Any, Any]:
    """Allowed range of a DP that is not user-settable (spec Math §M.1 'fixed')."""
    return (value, value)


# ---------------------------------------------------------------------------
# Sources (one string each, so every Param cites them identically)
# ---------------------------------------------------------------------------

SRC_ASHRAE_E = "ANSI/ASHRAE Addendum e to ANSI/ASHRAE Standard 160-2009"
ED_ASHRAE_E = "2016"
SRC_WMO = "WMO-No. 8, Vol. I, Annex 4.B, as reproduced in the WMO ETRP training unit 'Humidity Part 1 Introduction'"
ED_WMO = "2023"
SRC_HA_MOLD_INDICATOR = "Home Assistant core, homeassistant/components/mold_indicator/sensor.py"
ED_HA_MOLD_INDICATOR = "dev branch, fetched 2026"
SRC_OJANEN = (
    "Ojanen et al., 'Mold growth modeling of building structures using sensitivity classes of materials', Buildings XI"
)
ED_OJANEN = "2010"
SRC_SPEC = "Directive Labs Hygrisk design spec v0.2"
ED_SPEC = "2026"
LOC_DP = "Math §M.1 DP register"

# ---------------------------------------------------------------------------
# Psychrometrics (spec Math §M.3, D-08)
# ---------------------------------------------------------------------------

MAGNUS_E0_HPA = Param(
    6.112,
    unit="hPa",
    claims=("R3-30", "R7-18", "R8a-01"),
    source=SRC_WMO,
    edition=ED_WMO,
    locator="Annex 4.B (ETRP slide 14 / section 1.2), over water",
    label="PROVEN",
    why="Magnus prefactor for saturation vapor pressure over liquid water (P1).",
)
MAGNUS_A_WATER = Param(
    17.62,
    unit="1",
    claims=("R3-30", "R7-18", "R8a-01"),
    source=SRC_WMO,
    edition=ED_WMO,
    locator="Annex 4.B (ETRP slide 14 / section 1.2), over water",
    label="PROVEN",
    why="Magnus coefficient over liquid water; the same value Home Assistant core uses (P1).",
)
MAGNUS_B_WATER = Param(
    243.12,
    unit="°C",
    claims=("R3-30", "R7-18", "R8a-01"),
    source=SRC_WMO,
    edition=ED_WMO,
    locator="Annex 4.B (ETRP slide 14 / section 1.2), over water",
    label="PROVEN",
    why="Magnus coefficient over liquid water; the same value Home Assistant core uses (P1).",
)
MAGNUS_T_MIN_C = Param(
    -45.0,
    unit="°C",
    claims=("R3-30", "R7-18"),
    source=SRC_WMO,
    edition=ED_WMO,
    locator="Annex 4.B (ETRP slide 14 / section 1.2), validity range over water",
    label="PROVEN",
    why="Lower end of the Magnus validity range; applied only to values passed to e_w().",
)
MAGNUS_T_MAX_C = Param(
    60.0,
    unit="°C",
    claims=("R3-30", "R7-18"),
    source=SRC_WMO,
    edition=ED_WMO,
    locator="Annex 4.B (ETRP slide 14 / section 1.2), validity range over water",
    label="PROVEN",
    why="Upper end of the Magnus validity range; applied only to values passed to e_w().",
)
# Over ice (P2): frost point only, never the index. Verified 2026-10-07 from WMO-No. 8 (2023)
# Annex 4.B as quoted in the WMO ETRP training unit [WMO8-01, WMO8-02]; O-30 closed.
SRC_WMO_ICE = SRC_WMO
LOC_WMO_ICE = "Annex 4.B (ETRP 'Humidity Part 1 Introduction', PDF p. 13), over ice"
MAGNUS_A_ICE = Param(
    22.46,
    unit="1",
    claims=("R3-30", "WMO8-01"),
    source=SRC_WMO_ICE,
    edition=ED_WMO,
    locator=LOC_WMO_ICE,
    label="PROVEN",
    why="Magnus coefficient over ice, used only for the frost point (P2).",
)
MAGNUS_B_ICE = Param(
    272.62,
    unit="°C",
    claims=("R3-30", "WMO8-01"),
    source=SRC_WMO_ICE,
    edition=ED_WMO,
    locator=LOC_WMO_ICE,
    label="PROVEN",
    why="Magnus coefficient over ice, used only for the frost point (P2).",
)
MAGNUS_E0_ICE_HPA = Param(
    6.112,
    unit="hPa",
    claims=("WMO8-01",),
    source=SRC_WMO_ICE,
    edition=ED_WMO,
    locator=LOC_WMO_ICE,
    label="PROVEN",
    why="Magnus prefactor over ice for the frost point (P2); the same value as over water.",
)
MAGNUS_ICE_T_MIN_C = Param(
    -65.0,
    unit="°C",
    claims=("WMO8-02",),
    source=SRC_WMO_ICE,
    edition=ED_WMO,
    locator=LOC_WMO_ICE + ", validity range",
    label="PROVEN",
    why="Lower end of the over-ice Magnus validity range; applied only to the displayed frost point.",
)
MAGNUS_ICE_T_MAX_C = Param(
    0.0,
    unit="°C",
    claims=("WMO8-02",),
    source=SRC_WMO_ICE,
    edition=ED_WMO,
    locator=LOC_WMO_ICE + ", validity range",
    label="PROVEN",
    why="Upper end of the over-ice Magnus validity range; applied only to the displayed frost point.",
)
RH_PLAUSIBLE_PCT = Param(
    (0.0, 100.0),
    unit="%",
    claims=("R8a-05",),
    source=SRC_HA_MOLD_INDICATOR,
    edition=ED_HA_MOLD_INDICATOR,
    locator="_get_humidity_from_state() / validate_humidity",
    label="INFERRED",
    why="Relative humidity outside 0-100 % is not a reading; such input is invalid (canonical §E).",
)

# ---------------------------------------------------------------------------
# VTT mold index, ASHRAE 160-2009 Addendum e form (spec Math §M.4, D-01, D-02 closed)
# ---------------------------------------------------------------------------

# RHcrit cubic, Eq. 6-2a (VS/S) and 6-3a (MR/R): -0.00267 T^3 + 0.160 T^2 - 3.13 T + 100.
RHCRIT_C3 = Param(
    -0.00267,
    unit="%/°C³",
    claims=("ASH-E-03", "ASH-E-05"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a and Eq. 6-3a, p. 1",
    label="PROVEN",
    why="Cubic coefficient of the critical surface humidity curve (sign confirmed).",
)
RHCRIT_C2 = Param(
    0.160,
    unit="%/°C²",
    claims=("ASH-E-03", "ASH-E-05"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a and Eq. 6-3a, p. 1",
    label="PROVEN",
    why="Quadratic coefficient of the critical surface humidity curve (sign confirmed).",
)
RHCRIT_C1 = Param(
    -3.13,
    unit="%/°C",
    claims=("ASH-E-03", "ASH-E-05"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a and Eq. 6-3a, p. 1",
    label="PROVEN",
    why="Linear coefficient of the critical surface humidity curve (sign confirmed).",
)
RHCRIT_C0 = Param(
    100.0,
    unit="%",
    claims=("ASH-E-03", "ASH-E-05"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a and Eq. 6-3a, p. 1",
    label="PROVEN",
    why="Constant term of the critical surface humidity curve.",
)
RHCRIT_PLATEAU_VS_S_PCT = Param(
    80.0,
    unit="%",
    claims=("ASH-E-03",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a, p. 1",
    label="PROVEN",
    why="Critical surface humidity above 20 °C for the very sensitive and sensitive classes.",
)
RHCRIT_PLATEAU_MR_R_PCT = Param(
    85.0,
    unit="%",
    claims=("ASH-E-05",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-3a, p. 1",
    label="PROVEN",
    why="Critical surface humidity above 7 °C for the medium resistant and resistant classes.",
)
RHCRIT_POLY_MAX_VS_S_C = Param(
    20.0,
    unit="°C",
    claims=("ASH-E-03",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a, p. 1",
    label="PROVEN",
    why="The cubic applies up to 20 °C for the very sensitive and sensitive classes.",
)
RHCRIT_POLY_MAX_MR_R_C = Param(
    7.0,
    unit="°C",
    claims=("ASH-E-05",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-3a, p. 1",
    label="PROVEN",
    why="The cubic applies up to 7 °C for the medium resistant and resistant classes.",
)
GROWTH_MIN_TS_C = Param(
    0.0,
    unit="°C",
    claims=("ASH-E-03", "ASH-E-09"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-2a (RHcrit only for Ts > 0 °C) and Eq. 6-7, pp. 1-2",
    label="PROVEN",
    why="No growth at or below 0 °C surface temperature; those hours decline.",
)

# Growth denominator, Eq. 6-4a: f = 168 exp(-0.68 ln Ts - 13.9 ln RHs + 0.14 W + 66.02) h.
# The ASHRAE form has the W term only; there is NO surface-quality (SQ) term.
VTT_B0_H = Param(
    168.0,
    unit="h",
    claims=("ASH-E-06", "R2a-06"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-4a, p. 2",
    label="PROVEN",
    why="Prefactor of the growth-time denominator, in hours.",
)
VTT_B1 = Param(
    -0.68,
    unit="1",
    claims=("ASH-E-06", "R2a-06"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-4a, p. 2",
    label="PROVEN",
    why="Growth exponent on ln Ts (Ts in °C).",
)
VTT_B2 = Param(
    -13.9,
    unit="1",
    claims=("ASH-E-06", "R2a-06"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-4a, p. 2",
    label="PROVEN",
    why="Growth exponent on ln RHs (RHs in %).",
)
VTT_B3 = Param(
    66.02,
    unit="1",
    claims=("ASH-E-06", "R2a-06"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-4a, p. 2",
    label="PROVEN",
    why="Constant in the growth exponent; only ever used inside the log form.",
)
VTT_W_COEFF = Param(
    0.14,
    unit="1",
    claims=("ASH-E-06",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-4a, p. 2 (+0.14·W inside the exponent)",
    label="PROVEN",
    why="Weight of the class W term inside the growth exponent.",
)
VTT_K2_COEFF = Param(
    2.3,
    unit="1",
    claims=("ASH-E-07", "R2a-07"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-5, p. 2",
    label="PROVEN",
    why="Slope of the attenuation factor k2 = max(1 - exp(2.3 (M - Mmax)), 0).",
)
MMAX_C_SIGN = Param(
    -1.0,
    unit="1",
    claims=("ASH-E-08",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-6, p. 2",
    label="PROVEN",
    why="The C term of Mmax = A + B·x - C·x² is subtracted (sign confirmed).",
)
K1_SWITCH_M = Param(
    1.0,
    unit="index",
    claims=("ASH-E-06", "ASH-E-11"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-4a definitions and Table 6.1.2, pp. 2-3",
    label="PROVEN",
    why="k1 takes its 'M < 1' value below this index and its 'M ≥ 1' value from it.",
)

# Decline, Eq. 6-7 (non-overlapping 6 h / 24 h edges). tau = 1-based count of valid
# unfavorable hours; hour tau spans t_decl in (tau - 1, tau] (INFERRED arithmetic, V7).
DECLINE_RATE_0_6H = Param(
    -0.00133,
    unit="index/h",
    claims=("ASH-E-09",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-7, p. 2",
    label="PROVEN",
    why="Decline rate, times k3, for the first 6 unfavorable hours.",
)
DECLINE_RATE_6_24H = Param(
    0.0,
    unit="index/h",
    claims=("ASH-E-09",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-7, p. 2",
    label="PROVEN",
    why="No decline after 6 and up to 24 unfavorable hours.",
)
DECLINE_RATE_AFTER_24H = Param(
    -0.000667,
    unit="index/h",
    claims=("ASH-E-09",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-7, p. 2",
    label="PROVEN",
    why="Decline rate, times k3, after 24 unfavorable hours.",
)
DECLINE_T1_H = Param(
    6,
    unit="h",
    claims=("ASH-E-09",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-7, p. 2",
    label="PROVEN",
    why="End of the first decline window (t_decl ≤ 6 h).",
)
DECLINE_T2_H = Param(
    24,
    unit="h",
    claims=("ASH-E-09",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="Eq. 6-7, p. 2",
    label="PROVEN",
    why="End of the zero-decline window (6 h < t_decl ≤ 24 h).",
)
K3_DEFAULT = Param(
    0.1,
    unit="1",
    claims=("ASH-E-10", "R2a-23", "R2a-12"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="§6.1 under Eq. 6-7, p. 2",
    label="PROVEN",
    why="ASHRAE's decline coefficient when no material test data exist ('almost no decline').",
)
K3_RELATIVELY_LOW = Param(
    0.25,
    unit="1",
    claims=("R2a-12",),
    source=SRC_OJANEN,
    edition=ED_OJANEN,
    locator="Eq. 10 and Table 6, p. 8",
    label="PROVEN",
    why="Selectable decline coefficient: Ojanen's 'relatively low decline'.",
)
K3_SPRUCE = Param(
    0.3,
    unit="1",
    claims=("R2a-33",),
    source="Glass et al., ASTM STP1599",
    edition="2017",
    locator="p. 9",
    label="PROVEN",
    why="Selectable decline coefficient: the value Glass et al. took for OSB from spruce.",
)
K3_SIGNIFICANT = Param(
    0.5,
    unit="1",
    claims=("R2a-12",),
    source=SRC_OJANEN,
    edition=ED_OJANEN,
    locator="Eq. 10 and Table 6, p. 8",
    label="PROVEN",
    why="Selectable decline coefficient: Ojanen's 'significant decline'.",
)
K3_PINE_ORIGINAL = Param(
    1.0,
    unit="1",
    claims=("R2a-12",),
    source=SRC_OJANEN,
    edition=ED_OJANEN,
    locator="Eq. 10 and Table 6, p. 8",
    label="PROVEN",
    why="Selectable decline coefficient: pine in the original model, short periods.",
)
K3_CHOICES = (K3_DEFAULT, K3_RELATIVELY_LOW, K3_SPRUCE, K3_SIGNIFICANT, K3_PINE_ORIGINAL)

M_INITIAL = Param(
    0.0,
    unit="index",
    claims=("ASH-E-01",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="§6.1, Eq. 6-1, p. 1",
    label="PROVEN",
    why="Every series starts at M = 0; treating that as a building's real start is an assumption.",
)
M_MIN = Param(
    0.0,
    unit="index",
    claims=("ASH-E-01",),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="§6.1, Eq. 6-1, p. 1",
    label="PROVEN",
    why="The index has a minimum of 0; a negative result is set to 0.",
)
M_SCALE_MAX = Param(
    6.0,
    unit="index",
    claims=("R2a-02",),
    source=SRC_OJANEN,
    edition=ED_OJANEN,
    locator="Table 1, p. 4",
    label="INFERRED",
    why="The index scale ends at 6, so M is capped there (inferred from the scale).",
)


# Table 6.1.2 (ASH-E-11): k1 (M < 1), k1 (M ≥ 1), W, A, B, C per class.
def _t612(value: float, what: str) -> Param:
    return Param(
        value,
        unit="1",
        claims=("ASH-E-11",),
        source=SRC_ASHRAE_E,
        edition=ED_ASHRAE_E,
        locator="Table 6.1.2, p. 3",
        label="PROVEN",
        why=what,
    )


VS_K1_M_LT_1 = _t612(1.0, "Very sensitive: k1 while M < 1.")
VS_K1_M_GE_1 = _t612(2.0, "Very sensitive: k1 once M ≥ 1.")
VS_W = _t612(0, "Very sensitive: W term of the growth exponent.")
VS_A = _t612(1.0, "Very sensitive: A in Mmax.")
VS_B = _t612(7.0, "Very sensitive: B in Mmax.")
VS_C = _t612(2.0, "Very sensitive: C in Mmax.")
S_K1_M_LT_1 = _t612(0.578, "Sensitive: k1 while M < 1.")
S_K1_M_GE_1 = _t612(0.386, "Sensitive: k1 once M ≥ 1.")
S_W = _t612(1, "Sensitive: W term of the growth exponent.")
S_A = _t612(0.3, "Sensitive: A in Mmax.")
S_B = _t612(6.0, "Sensitive: B in Mmax.")
S_C = _t612(1.0, "Sensitive: C in Mmax.")
MR_K1_M_LT_1 = _t612(0.072, "Medium resistant: k1 while M < 1.")
MR_K1_M_GE_1 = _t612(0.097, "Medium resistant: k1 once M ≥ 1.")
MR_W = _t612(1, "Medium resistant: W term of the growth exponent.")
MR_A = _t612(0.0, "Medium resistant: A in Mmax.")
MR_B = _t612(5.0, "Medium resistant: B in Mmax.")
MR_C = _t612(1.5, "Medium resistant: C in Mmax.")
R_K1_M_LT_1 = _t612(0.033, "Resistant: k1 while M < 1.")
R_K1_M_GE_1 = _t612(0.014, "Resistant: k1 once M ≥ 1.")
R_W = _t612(1, "Resistant: W term of the growth exponent.")
R_A = _t612(0.0, "Resistant: A in Mmax.")
R_B = _t612(3.0, "Resistant: B in Mmax.")
R_C = _t612(1.0, "Resistant: C in Mmax.")

# ---------------------------------------------------------------------------
# DP register (spec Math §M.1; the single list). Durations in seconds, temperature
# differences in K. 'fixed' DPs carry allowed = (v, v).
# ---------------------------------------------------------------------------


def _dp(
    value: Any,
    unit: str,
    allowed: tuple[Any, Any],
    decision: str,
    why: str,
    claims: tuple[str, ...] = (),
) -> Param:
    return Param(
        value,
        unit=unit,
        claims=claims,
        source=SRC_SPEC,
        edition=ED_SPEC,
        locator=LOC_DP,
        label="DP",
        why=why,
        allowed=allowed,
        decision=decision,
    )


HOUR_MIN_COVERAGE_S = _dp(
    1800,
    "s",
    _fixed(1800),
    "D-09",
    "A required input needs at least 30 minutes of fresh value for the hour to be valid.",
)
HEARTBEAT_S = _dp(
    60,
    "s",
    _fixed(60),
    "D-09",
    "Closes hours even when sensors are quiet.",
)
STALE_SENSOR_S = _dp(
    7200,
    "s",
    (900, 86400),
    "D-10",
    "Some sensors report only about once an hour when steady; 2 hours allows one missed report.",
    claims=("R7-07",),
)
STALE_OUTDOOR_S = _dp(
    10800,
    "s",
    (900, 86400),
    "D-10",
    "Weather sources often refresh hourly or more slowly.",
)
FROZEN_LIMIT_S = _dp(
    86400,
    "s",
    (3600, 604800),
    "D-10",
    "Joint no-change test; long enough to avoid false alarms in stable spaces.",
)
PROBE_FROZEN_MOVEMENT_K = _dp(
    1.0,
    "K",
    (0.5, 5.0),
    "D-10 (ledger C-10, canonical §F; O-57 approved by the owner 2026-10-05)",
    "The surroundings must have moved by more than this for a non-changing probe to count as frozen.",
    claims=("R3-43", "R8b-10"),
)
AIR_PLAUSIBLE_C = _dp(
    (-90.0, 90.0),
    "°C",
    _fixed((-90.0, 90.0)),
    "D-10 (canonical §E; SO-2)",
    "Rejects air sensor faults only; hot attics can exceed +60 °C.",
)
OUTDOOR_PLAUSIBLE_C = _dp(
    (-90.0, 60.0),
    "°C",
    _fixed((-90.0, 60.0)),
    "D-10 (canonical §E; SO-2)",
    "Rejects outdoor sensor faults only; also bounds the ground reference entry.",
)
PROBE_PLAUSIBLE_C = _dp(
    (-90.0, 100.0),
    "°C",
    _fixed((-90.0, 100.0)),
    "D-10 (canonical §E; SO-2)",
    "Rejects probe faults only (sheathing peaks are not in research); also bounds manual surface readings.",
)
HOLD_ABOVE_TS_C = _dp(
    50.0,
    "°C",
    _fixed(50.0),
    "D-08",
    "Fungi grow at 0-50 °C and no upper limit for the model was found, so hotter hours are held.",
    claims=("R1-17", "R2b-06"),
)
TOLERANCE_RH_PCT = _dp(
    5.0,
    "%RH",
    (0.0, 20.0),
    "D-12",
    "Default sensor humidity tolerance from one chamber test; feeds only the tolerance attributes.",
    claims=("R8b-10",),
)
TOLERANCE_T_K = _dp(
    0.6,
    "K",
    (0.0, 5.0),
    "D-12",
    "Default sensor temperature tolerance from one chamber test; also the default probe tolerance.",
    claims=("R8b-10",),
)
RH_OFFSET_PCT = _dp(
    0.0,
    "%RH",
    (-20.0, 20.0),
    "D-12 (O-29)",
    "Per-sensor correction after a salt check; applied before vapor pressure, result clamped 0-100.",
)
C_GRID_POINTS = _dp(
    201,
    "1",
    _fixed(201),
    "D-03",
    "Uniform candidates for the cautious envelope, plus the dew point clipped into the band.",
)
F_C = _dp(
    0.50,
    "1",
    _fixed(0.50),
    "D-05",
    "Lowest steady-state dwelling wall factor in the research; not shown to be a lower limit.",
    claims=("R3-16",),
)
TO24_WINDOW_H = _dp(
    24,
    "h",
    _fixed(24),
    "D-05",
    "Thermal-inertia cold side; field factors swing under transients.",
    claims=("R8a-17",),
)
TO24_MIN_VALID_H = _dp(
    18,
    "h",
    _fixed(18),
    "D-05",
    "The 24-hour outdoor means need at least 18 valid hours, else they are unavailable.",
)
JOIST_OFFSET_K = _dp(
    5.0,
    "K",
    (0.0, 10.0),
    "D-05 (SO-3, legacy CR-3; O-57 approved by the owner 2026-10-05)",
    "Joists were about 5 °C cooler than crawl air in one vented crawl space study.",
    claims=("R3-43",),
)
REGIME_SIMILAR_K = _dp(
    2.0,
    "K",
    _fixed(2.0),
    "D-05 (canonical §G)",
    "Display-only thermal-regime band; gates nothing.",
)
TG_MIN_VALID_DAYS = _dp(
    365,
    "d",
    _fixed(365),
    "D-06",
    "A full year of valid daily outdoor means before a ground reference is learned.",
)
TG_WINDOW_DAYS = _dp(
    405,
    "d",
    _fixed(405),
    "D-06 (O-49)",
    "The valid days must fall within at most this many elapsed days (at least 90 % valid).",
)
TG_DAY_MIN_VALID_H = _dp(
    22,
    "h",
    _fixed(22),
    "D-06",
    "A day counts as valid with at least 22 of 24 valid hourly outdoor values (at least 90 %).",
)
NEAR_GRADE_WINDOW_D = _dp(
    30,
    "d",
    _fixed(30),
    "D-06",
    "Trailing outdoor mean compared with the ground reference; shallow soil follows the air with lag.",
    claims=("R3-39",),
)
NEAR_GRADE_PERSIST_DAYS = _dp(
    3,
    "d",
    _fixed(3),
    "D-06",
    "Raise after 3 true UTC days; clear after 3 false days.",
)
CALIB_MIN_DT_K = _dp(
    10.0,
    "K",
    _fixed(10.0),
    "D-05 (canonical §P)",
    "A 1 K reading error moves the factor by 0.10 at a 10 K indoor-outdoor difference.",
)
CALIB_MIN_HOURS = _dp(
    48,
    "h",
    _fixed(48),
    "D-05 (canonical §P; ledger C-27, C-33)",
    "Enough qualifying hours for a stable median.",
)
CALIB_MIN_DAYS = _dp(
    7,
    "d",
    _fixed(7),
    "D-05 (canonical §P)",
    "Qualifying hours must fall on at least 7 distinct UTC days.",
)
CALIB_MIN_SPOT_READINGS = _dp(
    3,
    "1",
    _fixed(3),
    "D-05 (canonical §P)",
    "At least 3 qualifying readings on different UTC days; one reading is a spot check only.",
)
CALIB_BUFFER_DAYS = _dp(
    30,
    "d",
    _fixed(30),
    "D-05 (canonical §P)",
    "Window of the calibration median; the accepted factor persists beyond it.",
)
CALIB_SAMPLES_MAX = _dp(
    2000,
    "rows",
    _fixed(2000),
    "D-05",
    "Bounds the stored size of the calibration samples.",
)
RING_HOURS = _dp(
    720,
    "h",
    _fixed(720),
    "D-11",
    "30-day hourly history; also the window of the 30-day diagnostics.",
)
RING_DECIMALS = _dp(
    4,
    "1",
    _fixed(4),
    "D-11",
    "History values are rounded for storage size; recompute is approximate at about 1e-4.",
)
HISTORY_SHORT_H = _dp(
    720,
    "h",
    _fixed(720),
    "D-11 (canonical §N)",
    "Starting from M = 0 is an assumption for the first 30 days.",
    claims=("R2a-33",),
)
COVERAGE_MIN_PCT = _dp(
    90,
    "%",
    _fixed(90),
    "D-11, D-12",
    "Data coverage below this raises DATA_GAPS (exactly 90 is off); also the confidence history rule.",
)
HIGH_CONF_MIN_H = _dp(
    720,
    "h",
    _fixed(720),
    "D-12",
    "High confidence needs at least 30 days since the first processed hour (monthly basis).",
    claims=("R2b-27", "R2b-32"),
)
HISTORY_BROKEN_GAP_H = _dp(
    72,
    "h",
    _fixed(72),
    "D-11",
    "A longer gap means the index does not know what happened (exactly 72 hours is off).",
)
# SO-8 approved by the owner (2026-10-05): the CR-1 set replaces the literal D-12 set.
# INPUT_STALE / INPUT_FROZEN / INPUT_INVALID drop confidence only when they hit the
# preferred surface input (probe or outdoor) and cause a fallback; that condition is
# applied in core/verdict.py. HISTORY_SHORT and DATA_GAPS never drop it (canonical §C).
CONFIDENCE_DROP_SET = _dp(
    ("SENSOR_RANGE", "HISTORY_BROKEN", "EQUIPMENT_HEAT", "INPUT_STALE", "INPUT_FROZEN", "INPUT_INVALID"),
    "codes",
    _fixed(("SENSOR_RANGE", "HISTORY_BROKEN", "EQUIPMENT_HEAT", "INPUT_STALE", "INPUT_FROZEN", "INPUT_INVALID")),
    "D-12 (SO-8 approved: CR-1 set)",
    "Data-quality codes that drop confidence one level, counted once.",
)
NEAR_BOUNDARY_BAND = _dp(
    0.5,
    "index",
    _fixed(0.5),
    "D-04 (SO-4)",
    "The model's authors estimate about ±0.5 index in their lab comparisons; field accuracy is unknown.",
    claims=("R2a-13",),
)
RHCRIT_DIV_GUARD = _dp(
    1e-12,
    "%RH",
    _fixed(1e-12),
    "D-01",
    "Division guard in Mmax when RHcrit is within this of 100 % (only for Ts below about 3e-13 °C).",
)
SOLVER_TS_FLOOR_C = _dp(
    1e-9,
    "°C",
    _fixed(1e-9),
    "D-13",
    "Lower bracket of the critical-temperature solver, just above 0 °C.",
)
SOLVER_TOL_K = _dp(
    1e-10,
    "K",
    _fixed(1e-10),
    "D-13",
    "Bisection stop for the critical-temperature solver.",
)
SOLVER_MAX_ITER = _dp(
    200,
    "1",
    _fixed(200),
    "D-13",
    "Bisection iteration cap for the critical-temperature solver.",
)
NAME_LENGTH = _dp(
    (1, 50),
    "characters",
    (1, 50),
    "D-14",
    "Space names fit the Home Assistant device-name display.",
)
DIAG_MAX_LIST_LEN = _dp(
    31,
    "values",
    _fixed(31),
    "D-21 (HA §7.18)",
    "A daily 30-day summary fits; an hourly series, which could locate a site, does not.",
)


# ---------------------------------------------------------------------------
# Time, bands, surface model, diagnostics (claims; spec Math §M.2, §M.10, §M.12, Surface §5)
# ---------------------------------------------------------------------------

HOUR_S = Param(
    3600,
    unit="s",
    claims=("ASH-E-01", "R7-31"),
    source=SRC_SPEC,
    edition=ED_SPEC,
    locator="Math §M.2 (hour index = floor(t / 3600)); §M.8",
    label="INFERRED",
    why="The model steps once per UTC clock hour; the index accumulates hourly and a 1-hour step correlated best.",
)
YEAR_DAYS = Param(
    365.25,
    unit="d",
    claims=("R3-33",),
    source="Kusuda and Achenbach, earth temperature model",
    edition="1965",
    locator="annual period T = 8766 h (R3-33)",
    label="INFERRED",
    why="Period of the one-harmonic annual fit used to learn the ground reference; no calendar dates are used.",
)
BAND_EDGE_LOW_WATCH = Param(
    1.0,
    unit="index",
    claims=("R2a-42", "R2b-17"),
    source="Viitanen et al., Energy Procedia 78",
    edition="2015",
    locator="Section 4 (interior traffic light)",
    label="PROVEN",
    why="Interior surfaces: up to index 1 is the green band (low); index exactly 1 is low by convention.",
)
BAND_EDGE_WATCH_ELEVATED = Param(
    2.0,
    unit="index",
    claims=("R2a-42", "R2b-17"),
    source="Viitanen et al., Energy Procedia 78",
    edition="2015",
    locator="Section 4 (interior traffic light)",
    label="PROVEN",
    why="Interior surfaces: above index 2 growth approaches visible (red).",
)
BAND_EDGE_ELEVATED_HIGH = Param(
    3.0,
    unit="index",
    claims=("R2a-02", "ASH-E-02"),
    source=SRC_ASHRAE_E,
    edition=ED_ASHRAE_E,
    locator="§6.1, p. 1 (M ≤ 3.00 design reference); Ojanen 2010 Table 1 (index 3 = visual findings)",
    label="INFERRED",
    why="Red is split at 3: index 3 means visual findings and M ≤ 3 is the design reference (never compliance).",
)
BAND_SHIFT_NON_INTERIOR = Param(
    1.0,
    unit="index",
    claims=("R2a-42",),
    source="Viitanen et al., Energy Procedia 78",
    edition="2015",
    locator="Section 4 (non-interior surfaces: each limit shifted up by one index)",
    label="PROVEN",
    why="Optional shifted band scheme (off by default); the shifted high edge at 4 is an inferred extension.",
)
SENSOR_RANGE_RH_PCT = Param(
    80.0,
    unit="%",
    claims=("R7-04", "R7-08"),
    source="Sensirion AG, SHT4x Datasheet",
    edition="2020",
    locator="Section 2.3; Section 4.8",
    label="PROVEN",
    why="Above 80 % RH many sensors are outside their recommended range and can creep upward (flag only).",
)
DESIGN_PRESET_OPEN_WALL_F = Param(
    0.70,
    unit="1",
    claims=("R3-11", "R2b-33"),
    source="IEA EBC Annex 14 'Condensation and Energy', Vol. 2 Guidelines & Practice",
    edition="1990",
    locator="p. 22",
    label="PROVEN",
    why="A design minimum temperature factor, not a typical wall value; well-insulated walls are warmer.",
)
DESIGN_PRESET_HIDDEN_SPOT_F = Param(
    0.50,
    unit="1",
    claims=("R3-16", "R3-17"),
    source="Carvill, Little, Lundberg (TU Dublin), AIVC paper",
    edition="year not shown in document",
    locator="Table 1 (Rsi 1.0 m²K/W); results near Table 1",
    label="PROVEN",
    why="Lowest wall factor found in the research, from one building with built-in furniture; low confidence.",
)
F_RANGE = Param(
    (0.0, 1.0),
    unit="1",
    claims=("R3-04",),
    source="Boroń and Marszałek, temperature factor f_Rsi definition",
    edition="see R3-04",
    locator="f_Rsi = (θsi − θe)/(θi − θe)",
    label="INFERRED",
    why="A temperature factor lies between outdoor (0) and indoor (1) air, so a user or calibrated f needs 0 < f ≤ 1.",
)
MEAN_RHS_APPLIES_MIN_C = Param(
    5.0,
    unit="°C",
    claims=("R2a-16",),
    source=SRC_ASHRAE_E,
    edition="2009 (criterion struck by Addendum e, 2016)",
    locator="§6.1 former criterion (a)",
    label="PROVEN",
    why="The superseded 30-day mean surface RH criterion applied only from 5 °C mean surface temperature.",
)
MEAN_RHS_APPLIES_MAX_C = Param(
    40.0,
    unit="°C",
    claims=("R2a-16",),
    source=SRC_ASHRAE_E,
    edition="2009 (criterion struck by Addendum e, 2016)",
    locator="§6.1 former criterion (a)",
    label="PROVEN",
    why="The superseded 30-day mean surface RH criterion applied only up to 40 °C mean surface temperature.",
)

# Wood EMC, Hailwood-Horrobin with FPL coefficients [R5-02]; Table 4-2 tops out at 95 % [R5-03].
SRC_FPL = "Glass and Zelinka, Wood Handbook Chapter 4 (FPL-GTR-282)"


def _emc(value: float, what: str) -> Param:
    return Param(
        value,
        unit="1",
        claims=("R5-02",),
        source=SRC_FPL,
        edition="2021",
        locator="Eq. 4-5",
        label="PROVEN",
        why=what,
    )


EMC_SCALE = _emc(1800.0, "Wood EMC: the 1800 / W scale factor.")
EMC_W0 = _emc(349.0, "Wood EMC: W constant term.")
EMC_W1 = _emc(1.29, "Wood EMC: W linear temperature term.")
EMC_W2 = _emc(0.0135, "Wood EMC: W quadratic temperature term.")
EMC_K0 = _emc(0.805, "Wood EMC: K constant term.")
EMC_K1T = _emc(0.000736, "Wood EMC: K linear temperature term.")
EMC_K2T = _emc(-0.00000273, "Wood EMC: K quadratic temperature term.")
EMC_K10 = _emc(6.27, "Wood EMC: K1 constant term.")
EMC_K11 = _emc(-0.00938, "Wood EMC: K1 linear temperature term.")
EMC_K12 = _emc(-0.000303, "Wood EMC: K1 quadratic temperature term.")
EMC_K20 = _emc(1.91, "Wood EMC: K2 constant term.")
EMC_K21 = _emc(0.0407, "Wood EMC: K2 linear temperature term.")
EMC_K22 = _emc(-0.000293, "Wood EMC: K2 quadratic temperature term.")
EMC_TERM2_FACTOR = _emc(2.0, "Wood EMC: the factor 2 in the 2·K1·K2·K²h² numerator term.")
EMC_MAX_RH_PCT = Param(
    95.0,
    unit="%",
    claims=("R5-03",),
    source=SRC_FPL,
    edition="2021",
    locator="Table 4-2, p. 4-4",
    label="PROVEN",
    why="Table 4-2 stops at 95 % RH; above it the wood EMC estimate is not shown.",
)

# Salt-check reference values (equilibrium RH over saturated salts) [R7-21, R7-22, R7-23].
SRC_GREENSPAN = "Greenspan, 'Humidity Fixed Points of Binary Saturated Aqueous Solutions', J. Res. NBS 81A(1)"


def _salt(value: float, claim: str, what: str) -> Param:
    return Param(
        value,
        unit="%",
        claims=(claim,),
        source=SRC_GREENSPAN,
        edition="1977",
        locator="Table 2",
        label="PROVEN",
        why=what,
    )


SALT_NACL_20C_PCT = _salt(75.47, "R7-22", "Sodium chloride salt-check reference at 20 °C.")
SALT_NACL_25C_PCT = _salt(75.29, "R7-22", "Sodium chloride salt-check reference at 25 °C.")
SALT_MGCL2_20C_PCT = _salt(33.07, "R7-21", "Magnesium chloride salt-check reference at 20 °C.")
SALT_MGCL2_25C_PCT = _salt(32.78, "R7-21", "Magnesium chloride salt-check reference at 25 °C.")
SALT_KCL_20C_PCT = _salt(
    85.11, "R7-23", "Potassium chloride salt-check reference at 20 °C (the 25 °C value is unconfirmed)."
)

# Register rows added per spec Part G finding #14 (values stated in the spec; fixed DPs).
PARAM_HASH_HEX_LEN = _dp(
    16,
    "characters",
    _fixed(16),
    "D-11 (Math §M.13; Part G #14)",
    "Length of the stored parameter hash; enough to tell when a setting has changed.",
)
DISPLAY_PRECISION_INDEX = _dp(
    2,
    "decimals",
    _fixed(2),
    "D-13 (HA §7.11.1; Part G #14)",
    "The mold index and the calibrated factor are shown with 2 decimals.",
)
TG_ENTRY_STEP = _dp(
    0.1,
    "K",
    _fixed(0.1),
    "D-06 (HA §7.6; Part G #14)",
    "Step of the ground reference entry field.",
)
HOURS_PER_DAY = _dp(
    24,
    "h",
    _fixed(24),
    "D-06 (UTC day index; canonical §P, Surface §5.4)",
    "A UTC day index is the hour index divided by 24 clock hours; no calendar or time zone is used.",
)
ADVICE_MAX_KEYS = _dp(
    3,
    "keys",
    _fixed(3),
    "D-15 (HA §7.17)",
    "At most three advice keys per space, in priority order, plus the footer.",
)


def all_params() -> dict[str, Param]:
    """Every Param defined in this module, by name (used by guards and tests)."""
    return {name: obj for name, obj in globals().items() if isinstance(obj, Param)}
