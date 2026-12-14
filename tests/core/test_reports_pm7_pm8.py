"""P-M7 and P-M8 (Test T3): **reported, not asserted** (D-03; O-51).

C is a cautious envelope, not a proven upper bound [ASH-E-09, R2a-11]. These tests measure
how often, and by how much, a surface inside C's band ends above M_C, and print the result.
The only assertions check that the report is well formed; a large number is a finding for
the README limitation text, never a test failure.

- ``MW_REPORT_SEED``: random seed (default fixed; the nightly workflow passes a random one).
- ``MW_REPORT_RUNS``: number of random runs (default small for CI; nightly runs more).
- ``MW_REPORT_DIR``: when set, each report is also written there as JSON (nightly artifact).
"""

from __future__ import annotations

import json
import os
import random
from pathlib import Path

from custom_components.dlabs_hygrisk.core import const as c
from custom_components.dlabs_hygrisk.core import psychro, series, vtt
from custom_components.dlabs_hygrisk.core.vtt import CLASSES

SEED = int(os.environ.get("MW_REPORT_SEED", "160"))
RUNS = int(os.environ.get("MW_REPORT_RUNS", "40"))
HOURS = 240  # ten days per run
K3S = tuple(p.value for p in c.K3_CHOICES)


def _write(name: str, report: dict) -> None:
    print(f"{name}: {json.dumps(report, sort_keys=True)}")
    out = os.environ.get("MW_REPORT_DIR")
    if out:
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / f"{name}.json").write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")


def _hour(rng: random.Random, ti: float) -> tuple[float, float, float]:
    """One hour: air T drifts, air RH random (damp-biased), band [t_cold, ti]."""
    ti = min(max(ti + rng.gauss(0.0, 1.0), 1.0), 40.0)
    rh = rng.uniform(55.0, 99.0)
    t_cold = ti - rng.uniform(0.0, 8.0)
    return ti, psychro.vapor_pressure(ti, rh), t_cold


def test_report_p_m7_l_above_c() -> None:
    """P-M7: L's Ts (air T) lies in C's band every hour. Report how often M_L > M_C, the
    largest M_L − M_C, and the excess per τ_C-reset event against 6 × |decline rate| × k3."""
    rng = random.Random(SEED)
    runs_with = 0
    max_diff = 0.0
    max_per_reset = 0.0  # in units of the per-reset figure
    hours_l_above = 0
    for _ in range(RUNS):
        cls = rng.choice(list(CLASSES.values()))
        k3 = rng.choice(K3S)
        m0 = rng.uniform(0.0, 4.0)
        lo, cc = vtt.SeriesState(m=m0), vtt.SeriesState(m=m0)
        ti = rng.uniform(5.0, 30.0)
        resets = 0
        above = False
        for _ in range(HOURS):
            ti, e, t_cold = _hour(rng, ti)
            l_fav_before = lo.tau
            vtt.step_from_e(lo, ti, e, cls, k3)
            res = series.envelope_step(cc, t_cold, ti, e, cls, k3)
            if res.favorable and lo.tau > l_fav_before:  # C reset τ while L stayed unfavorable
                resets += 1
            diff = lo.m - cc.m
            if diff > 0.0:
                above = True
                hours_l_above += 1
                max_diff = max(max_diff, diff)
                per_reset = c.DECLINE_T1_H.value * abs(c.DECLINE_RATE_0_6H.value) * k3
                max_per_reset = max(max_per_reset, diff / (max(resets, 1) * per_reset))
        runs_with += above
    report = {
        "seed": SEED,
        "runs": RUNS,
        "hours_per_run": HOURS,
        "runs_with_m_l_above_m_c": runs_with,
        "share_of_runs": runs_with / RUNS,
        "hours_with_m_l_above_m_c": hours_l_above,
        "max_m_l_minus_m_c": max_diff,
        "max_excess_per_tau_c_reset_over_6x_rate_x_k3": max_per_reset,
    }
    _write("P-M7", report)
    assert report["runs"] == RUNS and report["max_m_l_minus_m_c"] >= 0.0


def test_report_p_m8_in_band_exceedance() -> None:
    """P-M8: a random surface trajectory inside C's band each hour, against M_C. Report the
    exceedance rate (hours with M_surface > M_C) and the largest exceedance."""
    rng = random.Random(SEED + 1)
    hours = exceed_hours = 0
    max_exceed = 0.0
    for _ in range(RUNS):
        cls = rng.choice(list(CLASSES.values()))
        k3 = rng.choice(K3S)
        m0 = rng.uniform(0.0, 4.0)
        surf, cc = vtt.SeriesState(m=m0), vtt.SeriesState(m=m0)
        ti = rng.uniform(5.0, 30.0)
        for _ in range(HOURS):
            ti, e, t_cold = _hour(rng, ti)
            ts = rng.uniform(t_cold, ti)
            vtt.step_from_e(surf, ts, e, cls, k3)
            series.envelope_step(cc, t_cold, ti, e, cls, k3)
            hours += 1
            if surf.m > cc.m:
                exceed_hours += 1
                max_exceed = max(max_exceed, surf.m - cc.m)
    report = {
        "seed": SEED + 1,
        "runs": RUNS,
        "hours": hours,
        "hours_with_exceedance": exceed_hours,
        "exceedance_rate": exceed_hours / hours,
        "max_exceedance": max_exceed,
    }
    _write("P-M8", report)
    assert report["hours"] == RUNS * HOURS and report["max_exceedance"] >= 0.0
