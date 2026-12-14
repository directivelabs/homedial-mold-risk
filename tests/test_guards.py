"""Guard self-tests (spec Test T5 notes; canonical §M).

- G-1 runs over a sample file named SPEC_v0.2.md with a test-only banned list (synthetic
  strings, TP) and must fail without printing the term, so the redacted design documents
  cannot drop out of its scope silently.
- A missing BANNED_STRINGS secret fails G-1 with a message naming the secret.
- The repository itself has no G-2 to G-7 findings.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_guards", ROOT / "scripts" / "check_guards.py")
guards = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guards)

SYNTHETIC = "Zqxville\nRoom Vorpal-7"  # TP: synthetic strings, never real site data


def _run_g1(tmp_path: Path, name: str, text: str, banned: str | None = SYNTHETIC) -> list[str]:
    target = tmp_path / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    f = guards.Findings()
    guards.g1(f, banned, files=[target], root=tmp_path)
    return f.items


@pytest.mark.parametrize("name", ["SPEC_v0.2.md", "CLAUDE.md", "docs/DECISION_RECORD.md"])
def test_g1_scans_redacted_design_docs(tmp_path: Path, name: str) -> None:
    items = _run_g1(tmp_path, name, "intro\nThe site is in Zqxville.\n")
    assert len(items) == 1
    assert f"{name}:2" in items[0]
    assert "Zqxville" not in items[0]


def test_g1_whole_token_case_sensitive(tmp_path: Path) -> None:
    assert _run_g1(tmp_path, "a.md", "Zqxvillestreet and zqxville\n") == []
    assert len(_run_g1(tmp_path, "a.md", "see Room Vorpal-7.\n")) == 1


def test_g1_skips_examples(tmp_path: Path) -> None:
    assert _run_g1(tmp_path, "docs/examples/site.md", "Zqxville\n") == []


@pytest.mark.parametrize("banned", [None, "", "  \n "])
def test_g1_missing_secret_fails_with_clear_message(tmp_path: Path, banned) -> None:
    items = _run_g1(tmp_path, "a.md", "anything\n", banned=banned)
    assert len(items) == 1
    assert "BANNED_STRINGS" in items[0]


def test_repository_passes_g2_to_g7() -> None:
    f = guards.Findings()
    guards.g2(f)
    guards.g3(f)
    guards.g4(f)
    guards.g5(f)
    guards.g6(f, release=False)
    guards.g7(f)
    assert f.items == []


def test_g6_release_mode_passes_with_no_nir() -> None:
    """Release mode fails on any NIR label; none is left since O-30 closed."""
    f = guards.Findings()
    guards.g6(f, release=True)
    assert f.items == []
