#!/usr/bin/env python3
"""Generate docs/sources.md from core/const.py (CLAUDE.md §2.1; spec HA §7.19 item 7).

Every number the integration uses is a ``Param`` in ``core/const.py``. This script lists them
grouped by source, with edition, locator, claim IDs, label and the one-sentence reason, and
lists every design parameter (DP) with its allowed range and decision ID. Claim IDs resolve
in ``docs/EVIDENCE_LOG.md``. A test (tests/test_sources.py) checks that sources.md is current.

Usage: python script/gen_sources.py [--check]
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "custom_components" / "dlabs_hygrisk"))

from core import const  # noqa: E402  (standard library only; no Home Assistant import)

DST = ROOT / "docs" / "sources.md"

HEADER = """\
# Sources

Generated from `custom_components/dlabs_hygrisk/core/const.py` by `script/gen_sources.py`.
Do not edit by hand.

- Every number the integration uses is listed here with its source, edition, locator,
  research claim IDs, label and the reason shown in "Why this default?".
- Claim IDs (for example `ASH-E-06` or `R2a-13`) resolve in [`EVIDENCE_LOG.md`](EVIDENCE_LOG.md).
  That file also holds the text-only source note for ANSI/ASHRAE Addendum e to Standard
  160-2009 (2016). The standard itself is not included in this repository.
- Labels: PROVEN (taken directly from the cited claim), INFERRED (reasoned from cited
  claims), UNMEASURED (not known), NIR (not in research; must be verified before release),
  DP (design parameter: an engineering choice, not evidence).
"""


SOURCES = (
    (
        "ANSI/ASHRAE Addendum e to Standard 160-2009",
        "2016",
        "The mold index equations (text-only source note; the standard is not included)",
        "ASH-E-01 to ASH-E-13",
    ),
    (
        "ANSI/ASHRAE Standard 160",
        "2021 (current edition; checked 2026-10-04)",
        "Edition status only; no claim of conformance",
        "R2a-25",
    ),
    ("Ojanen et al., Buildings XI", "2010", "Sensitivity classes and decline coefficients", "see constants below"),
    ("Viitanen et al., Energy Procedia 78", "2015", "Traffic-light bands of the index", "R2a-42"),
    (
        "WMO-No. 8, Vol. I, Annex 4.B",
        "2023",
        "Magnus vapor-pressure formulas (water and ice) and their ranges",
        "R7-18, WMO8-01, WMO8-02",
    ),
    ("Greenspan, J. Res. NBS 81A(1)", "1977", "Saturated-salt humidity reference points", "R7-21, R7-22"),
    (
        "Demanega et al., Building and Environment 187 (chamber test)",
        "2021",
        "Consumer sensor tolerances (default tolerance)",
        "R8b-10",
    ),
    ("ASHRAE 62.2-2022, Addendum e", "2023", "Bathroom exhaust rates; US code context only", "R4b-01, R4b-02"),
    (
        "US EPA, A Brief Guide to Mold, Moisture and Your Home; NIOSH",
        "2012-2026",
        "24-48 h drying of wet materials",
        "R4b-09, R1-44, R6a-42",
    ),
)

AIR_RH_REFERENCES = (
    ("US EPA, A Brief Guide to Mold, Moisture and Your Home", "United States (federal guidance)", "R6a-01"),
    ("US CDC, About Mold", "United States (federal guidance)", "R6a-03"),
    (
        "NYC Dept. of Health and Mental Hygiene, Guidelines on Assessment and Remediation of Fungi in Indoor "
        "Environments",
        "New York City",
        "R6a-05",
    ),
    (
        "ASHRAE Position Document, Limiting Indoor Mold and Dampness in Buildings (air dew point, unoccupied hours)",
        "ASHRAE (US-based professional body)",
        "R6a-06, R9b-08",
    ),
)


def _references() -> str:
    lines = [
        "## Reference sources\n",
        "The main sources behind the model and the reference text (README §7.19 item 7). Claim IDs",
        "resolve in [`EVIDENCE_LOG.md`](EVIDENCE_LOG.md).\n",
        "| Source | Edition | Used for | Claims |",
        "|---|---|---|---|",
        *(f"| {a} | {b} | {u} | {k} |" for a, b, u, k in SOURCES),
        "",
        "**Air-RH references.** Each applies in its own jurisdiction. They concern air RH, not surface",
        "RH. Equivalents in other countries were not researched.\n",
        "| Reference | Jurisdiction | Claims |",
        "|---|---|---|",
        *(f"| {a} | {j} | {k} |" for a, j, k in AIR_RH_REFERENCES),
        "",
    ]
    return "\n".join(lines)


def _fmt(value: Any) -> str:
    if isinstance(value, tuple):
        return "(" + ", ".join(_fmt(v) for v in value) + ")"
    if isinstance(value, float):
        return repr(value)
    return str(value)


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _range(p: const.Param) -> str:
    if p.allowed is None:
        return "not set"
    lo, hi = p.allowed
    if lo == hi:
        return "fixed"
    return f"{_fmt(lo)} to {_fmt(hi)}"


def generate() -> str:
    params = const.all_params()
    counts: dict[str, int] = defaultdict(int)
    for p in params.values():
        counts[p.label] += 1
    lines = [HEADER, _references()]
    lines.append("## Summary\n")
    lines.append("| Label | Count |")
    lines.append("|---|---|")
    for label in const.LABELS:
        lines.append(f"| {label} | {counts[label]} |")
    lines.append("")

    by_source: dict[tuple[str, str], list[tuple[str, const.Param]]] = defaultdict(list)
    for name, p in params.items():
        if p.label != "DP":
            by_source[(p.source, p.edition)].append((name, p))
    lines.append("## Constants by source\n")
    for source, edition in sorted(by_source):
        lines.append(f"### {_cell(source)} ({_cell(edition)})\n")
        lines.append("| Name | Value | Unit | Label | Claims | Locator | Why |")
        lines.append("|---|---|---|---|---|---|---|")
        for name, p in sorted(by_source[(source, edition)]):
            claims = ", ".join(p.claims) or "none"
            lines.append(
                f"| `{name}` | {_cell(_fmt(p.value))} | {_cell(p.unit)} | {p.label} | {claims} "
                f"| {_cell(p.locator)} | {_cell(p.why)} |"
            )
        lines.append("")

    lines.append("## Design parameters\n")
    lines.append(
        'Design parameters are engineering choices, not evidence. "Fixed" means the value is not user-settable.\n'
    )
    lines.append("| Name | Value | Unit | Allowed range | Decision | Claims | Why |")
    lines.append("|---|---|---|---|---|---|---|")
    for name, p in sorted(params.items()):
        if p.label != "DP":
            continue
        claims = ", ".join(p.claims) or "none"
        lines.append(
            f"| `{name}` | {_cell(_fmt(p.value))} | {_cell(p.unit)} | {_cell(_range(p))} "
            f"| {_cell(p.decision or 'none')} | {claims} | {_cell(p.why)} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    out = generate()
    if "--check" in argv:
        if not DST.exists() or DST.read_text(encoding="utf-8") != out:
            print("docs/sources.md is out of date: run python script/gen_sources.py")
            return 1
        return 0
    DST.write_text(out, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
