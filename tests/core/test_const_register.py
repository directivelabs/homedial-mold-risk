"""Completeness of core/const.py (CLAUDE.md §2.1; spec Math §M.1 DP register; G-6 rule).

Every Param is complete; every DP has an allowed range and a decision ID and its default
lies in that range; O-57 ranges are the owner-approved ones; no NIR is left (O-30 closed:
the over-ice constants and range are cited to WMO-No. 8 Annex 4.B).
"""

from __future__ import annotations

import pytest

from custom_components.dlabs_hygrisk.core import const

PARAMS = const.all_params()

# Spec Math §M.1 DP register: every row must exist as a DP Param.
DP_REGISTER = {
    "HOUR_MIN_COVERAGE_S", "HEARTBEAT_S", "STALE_SENSOR_S", "STALE_OUTDOOR_S", "FROZEN_LIMIT_S",
    "PROBE_FROZEN_MOVEMENT_K", "AIR_PLAUSIBLE_C", "OUTDOOR_PLAUSIBLE_C", "PROBE_PLAUSIBLE_C",
    "HOLD_ABOVE_TS_C", "TOLERANCE_RH_PCT", "TOLERANCE_T_K", "RH_OFFSET_PCT", "C_GRID_POINTS", "F_C",
    "TO24_WINDOW_H", "TO24_MIN_VALID_H", "JOIST_OFFSET_K", "REGIME_SIMILAR_K", "TG_MIN_VALID_DAYS",
    "TG_WINDOW_DAYS", "TG_DAY_MIN_VALID_H", "NEAR_GRADE_WINDOW_D", "NEAR_GRADE_PERSIST_DAYS",
    "CALIB_MIN_DT_K", "CALIB_MIN_HOURS", "CALIB_MIN_DAYS", "CALIB_MIN_SPOT_READINGS",
    "CALIB_BUFFER_DAYS", "CALIB_SAMPLES_MAX", "RING_HOURS", "RING_DECIMALS", "HISTORY_SHORT_H",
    "COVERAGE_MIN_PCT", "HIGH_CONF_MIN_H", "HISTORY_BROKEN_GAP_H", "CONFIDENCE_DROP_SET",
    "NEAR_BOUNDARY_BAND", "RHCRIT_DIV_GUARD", "SOLVER_TS_FLOOR_C", "SOLVER_TOL_K", "SOLVER_MAX_ITER",
    "NAME_LENGTH", "DIAG_MAX_LIST_LEN",
    # Spec Part G #14 (values stated in the spec; fixed): hash length, display precision, T_g step.
    "PARAM_HASH_HEX_LEN", "DISPLAY_PRECISION_INDEX", "TG_ENTRY_STEP",
    # D-15 "at most 3 advice keys" (HA §7.17), needed by core/advice.py under G-6.
    "ADVICE_MAX_KEYS",
    # UTC day index (hour // 24) for calibration days; no calendar.
    "HOURS_PER_DAY",
}  # fmt: skip


@pytest.mark.parametrize("name", sorted(PARAMS))
def test_param_complete(name: str) -> None:
    p = PARAMS[name]
    assert p.label in const.LABELS
    assert p.unit and p.source and p.edition and p.locator and p.why
    if p.label in ("PROVEN", "INFERRED"):
        assert p.claims, f"{name}: {p.label} needs at least one claim ID"
    if p.label == "DP":
        assert p.allowed is not None and p.decision
    else:
        assert p.allowed is None and p.decision is None


def test_dp_register_is_complete() -> None:
    dps = {n for n, p in PARAMS.items() if p.label == "DP"}
    assert dps == DP_REGISTER


@pytest.mark.parametrize("name", sorted(DP_REGISTER))
def test_dp_default_within_allowed(name: str) -> None:
    p = PARAMS[name]
    lo, hi = p.allowed
    if isinstance(p.value, (int, float)):
        assert lo <= p.value <= hi
    else:
        assert p.allowed == (p.value, p.value) or p.allowed == p.value


def test_o57_owner_ranges() -> None:
    """O-57 approved by the owner 2026-10-05: joist offset 0-10 K (default 5);
    probe-frozen movement 0.5-5 K (default 1)."""
    assert (const.JOIST_OFFSET_K.value, const.JOIST_OFFSET_K.allowed) == (5.0, (0.0, 10.0))
    assert (const.PROBE_FROZEN_MOVEMENT_K.value, const.PROBE_FROZEN_MOVEMENT_K.allowed) == (1.0, (0.5, 5.0))
    assert "R3-43" in const.JOIST_OFFSET_K.claims
    assert set(const.PROBE_FROZEN_MOVEMENT_K.claims) == {"R3-43", "R8b-10"}


def test_no_nir_left() -> None:
    """The release build fails on any NIR (G-6). O-30 closed 2026-10-07: the over-ice
    prefactor and range are verified from WMO-No. 8 Annex 4.B [WMO8-01, WMO8-02]."""
    nir = {n for n, p in PARAMS.items() if p.label == "NIR"}
    assert nir == set()
    for name in ("MAGNUS_E0_ICE_HPA", "MAGNUS_A_ICE", "MAGNUS_B_ICE"):
        assert "WMO8-01" in getattr(const, name).claims, name
    assert (const.MAGNUS_ICE_T_MIN_C.value, const.MAGNUS_ICE_T_MAX_C.value) == (-65.0, 0.0)
    assert const.MAGNUS_ICE_T_MIN_C.claims == const.MAGNUS_ICE_T_MAX_C.claims == ("WMO8-02",)


def test_k3_choices_each_cited() -> None:
    values = sorted(p.value for p in const.K3_CHOICES)
    assert values == [0.1, 0.25, 0.3, 0.5, 1.0]
    assert all(p.claims and p.label == "PROVEN" for p in const.K3_CHOICES)
