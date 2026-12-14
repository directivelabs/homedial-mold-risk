"""Shared test setup.

Hypothesis profiles (Test T3): ``ci`` is derandomized with fixed example counts so runs
are reproducible; ``nightly`` uses random seeds with 10x more examples. Select with the
HYPOTHESIS_PROFILE environment variable (default ``ci``).
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

from hypothesis import HealthCheck, settings

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "tests" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

settings.register_profile(
    "ci", derandomize=True, max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow]
)
settings.register_profile("nightly", max_examples=2000, deadline=None, suppress_health_check=[HealthCheck.too_slow])
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))

# tests/ha needs Home Assistant (pytest-homeassistant-custom-component); the core suite does not.
HAS_HA = importlib.util.find_spec("homeassistant") is not None
collect_ignore = [] if HAS_HA else ["ha"]

if not HAS_HA:
    # Register the integration package without running its __init__ (which imports Home
    # Assistant), so core/ is imported exactly as it would be with no HA present. This also
    # proves at runtime that core/ needs nothing from Home Assistant (CLAUDE.md §2.2).
    import types

    _pkg = types.ModuleType("custom_components.dlabs_hygrisk")
    _pkg.__path__ = [str(ROOT / "custom_components" / "dlabs_hygrisk")]
    sys.modules.setdefault("custom_components.dlabs_hygrisk", _pkg)
