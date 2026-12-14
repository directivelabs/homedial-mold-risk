"""Every claim ID cited in the code resolves in docs/EVIDENCE_LOG.md (CLAUDE.md §2.1, §2.9)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAIM = re.compile(r"\b(R[1-9][ab]?-\d+[a-z]?|ASH-E-\d+|TW08-\d+|WMO8-\d+)\b")


def _cited() -> set[str]:
    ids: set[str] = set()
    for base in (ROOT / "custom_components", ROOT / "tests"):
        for path in base.rglob("*.py"):
            ids |= set(CLAIM.findall(path.read_text(encoding="utf-8")))
    return ids


def test_every_cited_claim_is_logged() -> None:
    log = (ROOT / "docs" / "EVIDENCE_LOG.md").read_text(encoding="utf-8")
    logged = set(re.findall(r"^\| (R[1-9][ab]?-\d+[a-z]?|ASH-E-\d+|TW08-\d+|WMO8-\d+) \|", log, flags=re.M))
    missing = sorted(_cited() - logged)
    assert not missing, f"claim IDs cited in code but not in docs/EVIDENCE_LOG.md: {missing}"


def test_every_claim_cited_in_shipped_docs_is_logged() -> None:
    """README, NOTICE and the generated or user-facing docs cite only logged claims."""
    log = (ROOT / "docs" / "EVIDENCE_LOG.md").read_text(encoding="utf-8")
    logged = set(re.findall(r"^\| (R[1-9][ab]?-\d+[a-z]?|ASH-E-\d+|TW08-\d+|WMO8-\d+) \|", log, flags=re.M))
    for name in ("README.md", "NOTICE", "docs/sources.md", "docs/validation_template.md"):
        cited = set(CLAIM.findall((ROOT / name).read_text(encoding="utf-8")))
        missing = sorted(cited - logged)
        assert not missing, f"{name} cites claim IDs missing from docs/EVIDENCE_LOG.md: {missing}"


def test_ash_e_note_complete() -> None:
    log = (ROOT / "docs" / "EVIDENCE_LOG.md").read_text(encoding="utf-8")
    for n in range(1, 14):
        assert f"| ASH-E-{n:02d} |" in log


def test_const_claims_are_logged() -> None:
    from custom_components.dlabs_hygrisk.core import const

    log = (ROOT / "docs" / "EVIDENCE_LOG.md").read_text(encoding="utf-8")
    for name, p in const.all_params().items():
        for claim in p.claims:
            assert f"| {claim} |" in log, f"{name} cites {claim}, missing from the evidence log"
