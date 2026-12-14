"""Evidence gate EG-2, EG-3 and the EG-5 record (Test T1; spec Math §M.5).

EG-1 (constant pins) is tests/core/test_const_pins.py. EG-4 is deleted (ledger C-01:
there is no contingency path). Any failure here stops the build.
"""

from __future__ import annotations

import pytest
import reference_impl as ref

from custom_components.dlabs_hygrisk.core import const, vtt

from .vector_data import VECTORS, assert_close


def test_eg2_v20_published_rhcrit_forms_agree() -> None:
    """EG-2 / V20: the °C form (Eq. 6-2a, core constants) and the °F form (Eq. 6-2b)
    agree only under the (-, +, -) sign pattern, to 0.02705 %RH [ASH-E-03, ASH-E-04]."""
    expected = VECTORS["V20"]
    core_c = (abs(const.RHCRIT_C3.value), const.RHCRIT_C2.value, abs(const.RHCRIT_C1.value), const.RHCRIT_C0.value)
    assert core_c == ref.RHCRIT_C_COEFFS
    coarse = ref.rhcrit_form_ranking([x * 0.5 for x in range(0, 41)])
    fine = ref.rhcrit_form_ranking([x * 0.01 for x in range(0, 2001)])
    assert list(coarse[0][1]) == expected["best_pattern_C"] == [-1, 1, -1]
    assert list(coarse[0][2]) == expected["best_pattern_F"] == [-1, 1, -1]
    assert list(fine[0][1]) == [-1, 1, -1]
    assert round(coarse[0][0], 5) == expected["grid_0.5C_41pts_best"]
    assert round(fine[0][0], 5) == expected["grid_0.01C_2001pts_best"]
    assert_close(coarse[1][0], expected["grid_0.5C_41pts_second"])
    assert_close(fine[1][0], expected["grid_0.01C_2001pts_second"])
    # The core's (signed) cubic matches the °F form over the whole cubic range.
    for i in range(0, 2001):
        t = i * 0.01
        assert abs(vtt.rh_crit(t, vtt.VERY_SENSITIVE) - ref.rhcrit_f_form(t * 1.8 + 32.0)) <= 0.02705 + 5e-6
    assert_close(ref.rhcrit_f_form(68.0), expected["F_form_at_68F"])
    assert_close(ref.rhcrit_f_form(44.6), expected["F_form_at_44.6F"])


@pytest.mark.parametrize("cls_key", sorted(vtt.CLASSES))
def test_eg3_v44_independent_implementation_agrees(cls_key: str) -> None:
    """EG-3 / V44: 12 weeks at a constant 25 °C / 95 % gives VS 5.125, S 2.685, MR 0.439,
    R 0.195 in the core, in the independent reference, and in the ASH-E source note."""
    s = vtt.SeriesState()
    for _ in range(24 * 7 * 12):
        vtt.step_surface(s, 25.0, 95.0, vtt.CLASSES[cls_key], const.K3_DEFAULT.value)
    ref_m = ref.run_constant(25.0, 95.0, cls_key, 24 * 7 * 12)[0].m
    assert s.m == ref_m  # same equations, same order of operations: bit-identical
    assert_close(s.m, VECTORS["V44"][cls_key])
    source_note = {"very_sensitive": 5.125, "sensitive": 2.685, "medium_resistant": 0.439, "resistant": 0.195}
    assert abs(s.m - source_note[cls_key]) <= 0.0005


def test_eg5_external_trajectory_none_found() -> None:
    """EG-5: no published numeric M(t) for a stated hourly input exists in the research
    set or in Addendum e (spec Math §M.15). Recorded as 'none found'; not blocking.
    This test documents the record and must be replaced if one is found."""
    external_trajectories: list[str] = []
    assert external_trajectories == []
