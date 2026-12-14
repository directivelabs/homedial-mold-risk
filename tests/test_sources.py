"""docs/sources.md is generated from core/const.py and must be current (spec HA §7.19 item 7)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _gen():
    spec = importlib.util.spec_from_file_location("gen_sources", ROOT / "script" / "gen_sources.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sources_md_is_current() -> None:
    gen = _gen()
    assert (ROOT / "docs" / "sources.md").read_text(encoding="utf-8") == gen.generate(), (
        "run python script/gen_sources.py"
    )


def test_every_param_and_dp_is_listed() -> None:
    from custom_components.dlabs_hygrisk.core import const

    text = (ROOT / "docs" / "sources.md").read_text(encoding="utf-8")
    for name, p in const.all_params().items():
        assert f"| `{name}` |" in text, name
        if p.label == "DP":
            assert p.decision is not None and p.decision in text, name
