"""Normative reference vectors (tests/core/vectors.json) and the printed-precision rule.

vectors.json is the reference's normative output (generic inputs only, ledger C-50).
A rounded value's tolerance is its printed precision (CLAUDE.md §6): half a unit in the
last printed place, with at least 3 decimals because the reference rounds to 3 (r3).
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

_PATH = Path(__file__).with_name("vectors.json")
VECTORS: dict[str, dict] = {v["id"]: v["outputs"] for v in json.loads(_PATH.read_text(encoding="utf-8"))}

MIN_DECIMALS = 3  # the reference's r3() rounding


def printed_tolerance(expected: float) -> float:
    exponent = Decimal(repr(expected)).as_tuple().exponent
    decimals = max(MIN_DECIMALS, -exponent if isinstance(exponent, int) else 0)
    return 0.5 * 10.0**-decimals


def assert_close(actual: float, expected: float) -> None:
    """Assert actual equals a printed vector value within its printed precision."""
    if isinstance(expected, bool) or expected is None:
        assert actual == expected
        return
    if isinstance(expected, int):
        assert actual == expected
        return
    tol = printed_tolerance(expected)
    # 1e-12 absorbs the float representation of the half-unit edge itself.
    assert abs(actual - expected) <= tol + 1e-12, f"{actual!r} vs {expected!r} (±{tol})"
