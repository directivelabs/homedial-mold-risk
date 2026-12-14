"""Core property tests for the VTT step (Test T3.2, T3.3; spec Math §M.4, §M.9).

Generators exclude inputs within 1e-9 (TP) of the branch edges (RHs = RHcrit, Ts = 0,
Ts = 50, the RHcrit joins at 20 / 7 °C, M = 1, M = Mmax). Each edge has its own vector
in test_vectors.py (V04, V12, TV-GROWTH-K).
"""

from __future__ import annotations

from hypothesis import assume, given
from hypothesis import strategies as st

from custom_components.dlabs_hygrisk.core import const, vtt

EDGE = 1e-9  # TP
K3S = st.sampled_from([p.value for p in const.K3_CHOICES])
CLASSES = st.sampled_from(sorted(vtt.CLASSES))
M = st.floats(min_value=0.0, max_value=6.0)
TS_GROW = st.floats(min_value=0.01, max_value=50.0)
RHS = st.floats(min_value=0.5, max_value=100.0)
TS_ANY = st.floats(min_value=-90.0, max_value=100.0)


def _away_from_edges(ts: float, rhs: float, cls: vtt.SensitivityClass, m: float) -> bool:
    if abs(ts) < EDGE or abs(ts - const.HOLD_ABOVE_TS_C.value) < EDGE:
        return False
    if abs(ts - cls.rhcrit_poly_max_c) < EDGE or abs(m - const.K1_SWITCH_M.value) < EDGE:
        return False
    return not (
        0 < ts <= const.HOLD_ABOVE_TS_C.value
        and (abs(rhs - vtt.rh_crit(ts, cls)) < EDGE or abs(m - vtt.m_max(ts, rhs, cls)) < EDGE)
    )


# P-M3 and the floor ----------------------------------------------------------------


@given(
    st.lists(st.tuples(st.one_of(st.none(), TS_ANY), st.one_of(st.none(), RHS)), min_size=1, max_size=60),
    CLASSES,
    K3S,
    M,
)
def test_p_m3_m_stays_in_0_to_6(hours, cls_key, k3, m0) -> None:
    s = vtt.SeriesState(m=m0)
    for ts, rhs in hours:
        vtt.step_surface(s, ts, rhs, vtt.CLASSES[cls_key], k3)
        assert 0.0 <= s.m <= 6.0


@given(st.floats(min_value=0.0, max_value=0.01), st.integers(min_value=0, max_value=60), K3S)
def test_m_floor_at_zero(m0: float, tau: int, k3: float) -> None:
    """Decline never takes M below 0; a negative result is set to exactly 0 [ASH-E-01]."""
    s = vtt.SeriesState(m=m0, tau=tau)
    for _ in range(200):
        vtt.step_surface(s, 20.0, 40.0, vtt.VERY_SENSITIVE, k3)
        assert s.m >= 0.0
    assert s.m == 0.0


# P-M4 -----------------------------------------------------------------------------------


@given(TS_ANY, st.one_of(st.none(), RHS), CLASSES, K3S, M, st.integers(min_value=0, max_value=100))
def test_p_m4_unfavorable_or_held_hours_never_raise_m(ts, rhs, cls_key, k3, m0, tau) -> None:
    cls = vtt.CLASSES[cls_key]
    assume(_away_from_edges(ts, rhs if rhs is not None else 0.0, cls, m0))
    s = vtt.SeriesState(m=m0, tau=tau)
    outcome = vtt.step_surface(s, ts, rhs, cls, k3)
    if outcome is not vtt.StepOutcome.GROWTH:
        assert s.m <= m0
    if outcome in (vtt.StepOutcome.HELD_HOT, vtt.StepOutcome.PAUSED_GAP):
        assert (s.m, s.tau) == (m0, tau)


# P-M2 monotonicity of growth in RHs ------------------------------------------------------


@given(
    st.floats(min_value=0.1, max_value=50.0),
    st.floats(min_value=0.0, max_value=1.0),
    st.floats(min_value=0.0, max_value=1.0),
    CLASSES,
    st.floats(min_value=0.0, max_value=0.99),
)
def test_p_m2_growth_increment_rises_with_surface_rh(ts, u1, u2, cls_key, m) -> None:
    """P-M2: at fixed Ts > 0 with RHs above RHcrit and M below Mmax, ΔM rises with RHs."""
    cls = vtt.CLASSES[cls_key]
    rc = vtt.rh_crit(ts, cls)
    lo, hi = (rc + (100.0 - rc) * u for u in sorted((u1, u2)))
    assume(hi - lo > 1e-6)
    assume(_away_from_edges(ts, lo, cls, m) and _away_from_edges(ts, hi, cls, m))
    assume(vtt.is_favorable(ts, lo, cls) and m < vtt.m_max(ts, lo, cls))
    assert vtt.growth_increment(m, ts, hi, cls) > vtt.growth_increment(m, ts, lo, cls)


# Decline timer (V7) and gap pause (P-S6) -------------------------------------------------


@given(st.lists(st.sampled_from(["dry", "wet", "gap", "hot", "frozen"]), min_size=1, max_size=80), K3S)
def test_decline_timer_counts_valid_unfavorable_hours_only(kinds, k3) -> None:
    """τ is the 1-based count of consecutive VALID unfavorable hours [ASH-E-09]; growth
    resets it to 0; gaps and held hours leave M and τ unchanged (D-11)."""
    cls = vtt.VERY_SENSITIVE
    hour = {"dry": (20.0, 50.0), "wet": (20.0, 97.0), "gap": (None, None), "hot": (55.0, 100.0), "frozen": (-5.0, None)}
    s = vtt.SeriesState(m=2.0)
    expected_tau = 0
    for kind in kinds:
        m_before, tau_before = s.m, s.tau
        outcome = vtt.step_surface(s, *hour[kind], cls, k3)
        if kind in ("dry", "frozen"):
            expected_tau += 1
            assert outcome is vtt.StepOutcome.DECLINE
            assert s.m == max(m_before + vtt.decline_rate(expected_tau, k3), 0.0)
        elif kind == "wet":
            expected_tau = 0
            assert outcome is vtt.StepOutcome.GROWTH
        else:
            assert (s.m, s.tau) == (m_before, tau_before)
        assert s.tau == expected_tau


def test_decline_window_after_gap_continues_not_restarts() -> None:
    """A gap inside a dry spell pauses the timer: the 7th dry hour is in the zero window."""
    s = vtt.SeriesState(m=2.0)
    for _ in range(6):
        vtt.step_surface(s, 20.0, 50.0, vtt.VERY_SENSITIVE, 1.0)
    m6 = s.m
    for _ in range(5):
        vtt.step_surface(s, None, None, vtt.VERY_SENSITIVE, 1.0)
    vtt.step_surface(s, 20.0, 50.0, vtt.VERY_SENSITIVE, 1.0)
    assert s.tau == 7
    assert s.m == m6


def test_rhs_equal_rhcrit_declines() -> None:
    """V8: RHs = RHcrit exactly is a decline hour."""
    rc = vtt.rh_crit(25.0, vtt.VERY_SENSITIVE)
    s = vtt.SeriesState(m=1.0)
    assert vtt.step_surface(s, 25.0, rc, vtt.VERY_SENSITIVE, 0.1) is vtt.StepOutcome.DECLINE


def test_tv_growth_k() -> None:
    """TV-GROWTH-K: k1 per class either side of M = 1; k2(M = Mmax) = 0 [ASH-E-07, ASH-E-11]."""
    expected = {
        "very_sensitive": (1, 2),
        "sensitive": (0.578, 0.386),
        "medium_resistant": (0.072, 0.097),
        "resistant": (0.033, 0.014),
    }
    for key, (below, above) in expected.items():
        cls = vtt.CLASSES[key]
        assert vtt.k1(0.999999, cls) == below
        assert vtt.k1(1.0, cls) == above
    assert vtt.k2(3.0, 3.0) == 0.0
    assert vtt.k2(4.0, 3.0) == 0.0
    assert vtt.growth_increment(6.0, 20.0, 100.0, vtt.VERY_SENSITIVE) == 0.0


def test_is_favorable_false_at_or_below_freezing() -> None:
    """V8: no growth branch at Ts ≤ 0 °C, whatever the surface humidity [ASH-E-03, ASH-E-09]."""
    for ts in (0.0, -0.5, -46.0):
        assert vtt.is_favorable(ts, 100.0, vtt.VERY_SENSITIVE) is False


def test_non_finite_vapor_pressure_pauses_never_zero() -> None:
    """A NaN or ±inf vapor pressure is invalid input: the hour pauses (CLAUDE.md §2.3)."""
    for e in (float("nan"), float("inf")):
        s = vtt.SeriesState(m=1.2, tau=2)
        assert vtt.step_from_e(s, 20.0, e, vtt.VERY_SENSITIVE, 0.1) is vtt.StepOutcome.PAUSED_GAP
        assert (s.m, s.tau, s.paused_hours) == (1.2, 2, 1)
