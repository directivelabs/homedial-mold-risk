"""Shown name and links after the rename to Homedial Mold Risk (CLAUDE.md §0; rows 327, FinLegal 2026-12-10).

Users see "Homedial Mold Risk". The hidden code name and domain ``dlabs_hygrisk`` stay
(entity IDs, class names, file names). The old shown names "Hygrisk" and "Mold Watch",
the planned personal repository link and the old planned public repository must not reach
anything Home Assistant or HACS shows.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION = ROOT / "custom_components" / "dlabs_hygrisk"
NAME = "Homedial Mold Risk"
REPO = "https://github.com/directivelabs/homedial-mold-risk"
OLD = re.compile(r"Hygrisk|AxiomDev135/hygrisk|(?i:mou?ld[ -]?watch)")


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _const(name: str) -> str:
    text = (INTEGRATION / "const.py").read_text(encoding="utf-8")
    text += (INTEGRATION / "entity.py").read_text(encoding="utf-8")
    found = re.search(rf'^{name}(?:: Final)? = "([^"]*)"', text, re.MULTILINE)
    assert found, name
    return found.group(1)


def test_hacs_and_manifest_show_the_public_name() -> None:
    assert _json(ROOT / "hacs.json")["name"] == NAME
    manifest = _json(INTEGRATION / "manifest.json")
    assert manifest["domain"] == "dlabs_hygrisk"
    assert manifest["name"] == NAME
    assert manifest["documentation"] == f"{REPO}#readme"
    assert manifest["issue_tracker"] == f"{REPO}/issues"


def test_setup_form_links_and_device_model() -> None:
    assert _const("README_URL") == f"{REPO}#readme"
    assert _const("SITE_MODEL") == f"{NAME} site"


def test_setup_form_text_uses_the_public_name() -> None:
    for path in (INTEGRATION / "strings.json", *sorted((INTEGRATION / "translations").glob("*.json"))):
        description = _json(path)["config"]["step"]["user"]["description"]
        assert description.startswith(f"{NAME} estimates"), path.name


def test_no_old_name_in_shown_files() -> None:
    shown = [
        ROOT / "hacs.json",
        ROOT / "NOTICE",
        INTEGRATION / "manifest.json",
        INTEGRATION / "strings.json",
        *sorted((INTEGRATION / "translations").glob("*.json")),
        ROOT / "vm_kit" / "custom_components" / "mw_test_fake" / "manifest.json",
        ROOT / "README.md",
        ROOT / "CHANGELOG.md",
        ROOT / "pyproject.toml",
    ]
    hits = [p.relative_to(ROOT).as_posix() for p in shown if OLD.search(p.read_text(encoding="utf-8"))]
    assert hits == []


def test_vm_kit_fake_manifest_names_the_product() -> None:
    manifest = _json(ROOT / "vm_kit" / "custom_components" / "mw_test_fake" / "manifest.json")
    assert manifest["name"] == f"{NAME} VM kit fake sensors"
    assert manifest["documentation"] == f"{REPO}/tree/main/vm_kit"


def test_terms_link_and_name_everywhere_shown() -> None:
    # FinLegal 2026-12-10: link /terms (never terms.html) and call it "Terms of Service".
    assert _const("TERMS_URL") == "https://directivelabs.app/terms"
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert "Directive Labs Terms of Service apply: https://directivelabs.app/terms\n" in notice
    for path in (ROOT / "NOTICE", INTEGRATION / "strings.json", *sorted((INTEGRATION / "translations").glob("*.json"))):
        text = path.read_text(encoding="utf-8")
        assert "Terms and Conditions" not in text, path.name
        assert "terms.html" not in text, path.name
    for path in (INTEGRATION / "strings.json", *sorted((INTEGRATION / "translations").glob("*.json"))):
        description = _json(path)["config"]["step"]["user"]["description"]
        assert "[Directive Labs Terms of Service]({terms_url})" in description, path.name
