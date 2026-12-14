"""README contents that must not drift (spec HA §7.19, §7.21; CLAUDE.md §9, §2.11)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
FOOTER = (
    "This is a moisture-risk estimate from sensors, not a mold test. It cannot see inside walls. "
    "A professional inspection is the reliable check."
)


def test_footer_ends_the_readme() -> None:
    assert README.rstrip().endswith(FOOTER)


def test_terms_link_present() -> None:
    # FinLegal 2026-12-10: the live page is /terms and is called "Terms of Service".
    assert "Directive Labs Terms of Service apply: <https://directivelabs.app/terms>." in README
    assert "terms.html" not in README
    assert "Terms and Conditions" not in README


def test_flag_catalogue_matches_strings() -> None:
    strings = json.loads((ROOT / "custom_components" / "dlabs_hygrisk" / "strings.json").read_text("utf-8"))
    flags = strings["entity"]["binary_sensor"]["result_limited"]["state_attributes"]["flags"]["state"]
    for key, text in flags.items():
        assert f"| `{key}` | {text.replace('|', '\\|')} |" in README, key


def test_who_quotes_are_verbatim_from_the_evidence_log() -> None:
    log = (ROOT / "docs" / "EVIDENCE_LOG.md").read_text(encoding="utf-8")
    flat = " ".join(README.replace("> ", "").split())
    for claim in ("R1-42", "R6a-14"):
        row = next(line for line in log.splitlines() if line.startswith(f"| {claim} |"))
        quote = row.split("— ", 1)[1].split(" |", 1)[0].strip()
        assert quote in flat, claim
