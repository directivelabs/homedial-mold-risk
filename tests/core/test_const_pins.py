"""EG-1 constant pins (Test T1; spec Math §M.5; D-02 closed).

Every VTT constant in core/const.py must equal its value in ANSI/ASHRAE Addendum e to
Standard 160-2009 (2016), as logged in the text-only source note (ASH-E-01 to ASH-E-13,
docs/EVIDENCE_LOG.md), and carry that claim ID, source, edition and locator.
A failure here stops the build: the release workflow refuses to tag.

The literals below are the pins. They are copied from the source note, not from core/.
"""

from __future__ import annotations

import pytest

from custom_components.dlabs_hygrisk.core import const, vtt

ASHRAE_SOURCE = "ANSI/ASHRAE Addendum e to ANSI/ASHRAE Standard 160-2009"

# name: (pinned value, required ASH-E claim, locator fragment)
PINS = {
    # RHcrit cubic, plateaus and branch limits [ASH-E-03, ASH-E-05]
    "RHCRIT_C3": (-0.00267, "ASH-E-03", "Eq. 6-2a"),
    "RHCRIT_C2": (0.160, "ASH-E-03", "Eq. 6-2a"),
    "RHCRIT_C1": (-3.13, "ASH-E-03", "Eq. 6-2a"),
    "RHCRIT_C0": (100.0, "ASH-E-03", "Eq. 6-2a"),
    "RHCRIT_PLATEAU_VS_S_PCT": (80.0, "ASH-E-03", "Eq. 6-2a"),
    "RHCRIT_POLY_MAX_VS_S_C": (20.0, "ASH-E-03", "Eq. 6-2a"),
    "RHCRIT_PLATEAU_MR_R_PCT": (85.0, "ASH-E-05", "Eq. 6-3a"),
    "RHCRIT_POLY_MAX_MR_R_C": (7.0, "ASH-E-05", "Eq. 6-3a"),
    "GROWTH_MIN_TS_C": (0.0, "ASH-E-03", "Eq. 6-2a"),
    # Growth denominator [ASH-E-06]
    "VTT_B0_H": (168.0, "ASH-E-06", "Eq. 6-4a"),
    "VTT_B1": (-0.68, "ASH-E-06", "Eq. 6-4a"),
    "VTT_B2": (-13.9, "ASH-E-06", "Eq. 6-4a"),
    "VTT_B3": (66.02, "ASH-E-06", "Eq. 6-4a"),
    "VTT_W_COEFF": (0.14, "ASH-E-06", "Eq. 6-4a"),
    "K1_SWITCH_M": (1.0, "ASH-E-11", "Table 6.1.2"),
    # k2 and Mmax [ASH-E-07, ASH-E-08]
    "VTT_K2_COEFF": (2.3, "ASH-E-07", "Eq. 6-5"),
    "MMAX_C_SIGN": (-1.0, "ASH-E-08", "Eq. 6-6"),
    # Decline [ASH-E-09] and k3 [ASH-E-10]
    "DECLINE_RATE_0_6H": (-0.00133, "ASH-E-09", "Eq. 6-7"),
    "DECLINE_RATE_6_24H": (0.0, "ASH-E-09", "Eq. 6-7"),
    "DECLINE_RATE_AFTER_24H": (-0.000667, "ASH-E-09", "Eq. 6-7"),
    "DECLINE_T1_H": (6, "ASH-E-09", "Eq. 6-7"),
    "DECLINE_T2_H": (24, "ASH-E-09", "Eq. 6-7"),
    "K3_DEFAULT": (0.1, "ASH-E-10", "Eq. 6-7"),
    # M0 and floor [ASH-E-01]
    "M_INITIAL": (0.0, "ASH-E-01", "Eq. 6-1"),
    "M_MIN": (0.0, "ASH-E-01", "Eq. 6-1"),
}

# Table 6.1.2 [ASH-E-11]: k1 (M < 1), k1 (M >= 1), W, A, B, C.
TABLE_6_1_2 = {
    "VS": (1, 2, 0, 1, 7, 2),
    "S": (0.578, 0.386, 1, 0.3, 6, 1),
    "MR": (0.072, 0.097, 1, 0, 5, 1.5),
    "R": (0.033, 0.014, 1, 0, 3, 1),
}
for _cls, _vals in TABLE_6_1_2.items():
    for _field, _v in zip(("K1_M_LT_1", "K1_M_GE_1", "W", "A", "B", "C"), _vals, strict=True):
        PINS[f"{_cls}_{_field}"] = (_v, "ASH-E-11", "Table 6.1.2")


@pytest.mark.parametrize("name", sorted(PINS))
def test_pin(name: str) -> None:
    value, claim, locator = PINS[name]
    p = getattr(const, name)
    assert isinstance(p, const.Param)
    assert p.value == value, f"{name} = {p.value!r}, ASHRAE value {value!r}"
    assert claim in p.claims, f"{name} must cite {claim}"
    assert p.source == ASHRAE_SOURCE
    assert p.edition == "2016"
    assert locator in p.locator
    assert p.label == "PROVEN"
    assert p.why


def test_no_surface_quality_term() -> None:
    """The ASHRAE form has the +0.14·W term only; no SQ term exists [ASH-E-06]."""
    names = const.all_params()
    assert not [n for n in names if "SQ" in n.split("_")]


def test_classes_built_from_pins() -> None:
    """core/vtt.py builds its four classes from the pinned Table 6.1.2 Params."""
    expected = {
        "very_sensitive": ("VS", 80.0, 20.0),
        "sensitive": ("S", 80.0, 20.0),
        "medium_resistant": ("MR", 85.0, 7.0),
        "resistant": ("R", 85.0, 7.0),
    }
    assert set(vtt.CLASSES) == set(expected)
    for key, (short, plateau, poly_max) in expected.items():
        cls = vtt.CLASSES[key]
        k1a, k1b, w, a, b, c = TABLE_6_1_2[short]
        assert (cls.k1_m_lt_1, cls.k1_m_ge_1, cls.w, cls.a, cls.b, cls.c) == (k1a, k1b, w, a, b, c)
        assert (cls.rhcrit_plateau_pct, cls.rhcrit_poly_max_c) == (plateau, poly_max)


def test_decline_edges_are_non_overlapping() -> None:
    """Eq. 6-7: τ ≤ 6 → -0.00133·k3; 7 ≤ τ ≤ 24 → 0; τ ≥ 25 → -0.000667·k3 [ASH-E-09]."""
    k3 = 1.0
    assert vtt.decline_rate(6, k3) == -0.00133
    assert vtt.decline_rate(7, k3) == 0.0
    assert vtt.decline_rate(24, k3) == 0.0
    assert vtt.decline_rate(25, k3) == -0.000667


def test_m0_and_floor() -> None:
    """M(0) = 0 and a negative result is set to 0 [ASH-E-01]."""
    s = vtt.SeriesState()
    assert s.m == 0.0
    vtt.step_surface(s, 20.0, 50.0, vtt.VERY_SENSITIVE, 1.0)
    assert s.m == 0.0


def test_mmax_c_is_subtracted() -> None:
    """Mmax at RHs = 100 is A + B - C: VS 6.0, S 5.3, MR 3.5, R 2.0 [ASH-E-08, ASH-E-11]."""
    got = {k: vtt.m_max(20.0, 100.0, c) for k, c in vtt.CLASSES.items()}
    assert got == pytest.approx({"very_sensitive": 6.0, "sensitive": 5.3, "medium_resistant": 3.5, "resistant": 2.0})
