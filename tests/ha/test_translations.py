"""Translations (CLAUDE.md §2.11; spec HA §7.17; Test H-21 for the flow part).

- translations/en.json and en-GB.json equal the output of script/gen_translations.py (no [%key:%]).
- config_subentries.space has entry_type and initiate_flow.user and no title.
- Every select translation_key and every error key used in config_flow.py has text.
- Texts follow the static rules: no placeholders in selector options, US spelling in en.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = ROOT / "custom_components" / "dlabs_hygrisk"
STRINGS = json.loads((INTEGRATION / "strings.json").read_text(encoding="utf-8"))
FLOW_SRC = (INTEGRATION / "config_flow.py").read_text(encoding="utf-8")

_spec = importlib.util.spec_from_file_location("gen_translations", ROOT / "script" / "gen_translations.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


def test_en_json_is_generated_from_strings() -> None:
    en = (INTEGRATION / "translations" / "en.json").read_text(encoding="utf-8")
    assert en == gen.generate()
    assert "[%key:" not in en


def test_subentry_strings_shape() -> None:
    space = STRINGS["config_subentries"]["space"]
    assert space["entry_type"] and space["initiate_flow"]["user"]
    assert "title" not in space
    assert "title" not in STRINGS["config"]


def test_every_select_translation_key_has_options() -> None:
    keys = set(re.findall(r'_select\(\s*[A-Z_]+,\s*"([a-z_]+)"\s*\)', FLOW_SRC))
    assert keys, "no select keys found"
    from custom_components.dlabs_hygrisk import const as k

    expected = {
        "space_type": k.SPACE_TYPES,
        "exterior_surface": k.EXTERIOR_SURFACE_OPTIONS,
        "ground_contact": k.GROUND_CONTACT_OPTIONS,
        "wall_covering": k.WALL_COVERING_OPTIONS,
        "crawl_type": k.CRAWL_TYPE_OPTIONS,
        "attic_type": k.ATTIC_TYPE_OPTIONS,
        "spot_preset": k.SPOT_PRESET_OPTIONS,
        "material_class": k.MATERIAL_CLASS_OPTIONS,
        "decline_coefficient": k.DECLINE_COEFFICIENT_OPTIONS,
        "band_scheme": k.BAND_SCHEME_OPTIONS,
        "calibration_mode": k.CALIBRATION_MODE_OPTIONS,
        "temperature_unit": k.TEMPERATURE_UNIT_OPTIONS,
        "agency_reference": k.AGENCY_REFERENCES,
    }
    assert keys <= set(expected)
    for key in keys:
        assert set(STRINGS["selector"][key]["options"]) == set(expected[key]), key
    assert set(STRINGS["selector"]["reading_source"]["options"]) == set(k.READING_SOURCE_OPTIONS)


def test_every_error_key_has_text() -> None:
    used = set(re.findall(r'errors\[[A-Z_]+\] = "([a-z_]+)"', FLOW_SRC))
    known = set(STRINGS["config"]["error"]) | set(STRINGS["config_subentries"]["space"]["error"])
    assert used and used <= known


def test_salt_check_help_at_the_allowlisted_key() -> None:
    step = STRINGS["config_subentries"]["space"]["step"]["sensor_accuracy"]
    assert "75.47" in step["data_description"]["salt_check_date"]


def test_us_spelling_in_en() -> None:
    en = (INTEGRATION / "translations" / "en.json").read_text(encoding="utf-8")
    assert not re.search(r"\bmould\b", en, re.IGNORECASE)


def _keys(node: object, prefix: str = "") -> set[str]:
    if isinstance(node, dict):
        return {k for key, v in node.items() for k in _keys(v, f"{prefix}/{key}")} | {prefix}
    return {prefix}


def test_en_gb_is_generated_with_the_same_keys() -> None:
    """en-GB.json (optional, CLAUDE.md §2.11) is en.json with British spelling only."""
    gb_text = (INTEGRATION / "translations" / "en-GB.json").read_text(encoding="utf-8")
    assert gb_text == gen.generate_gb()
    gb, en = json.loads(gb_text), json.loads(gen.generate())
    assert _keys(gb) == _keys(en)
    assert gen.PRODUCT_NAME in gb_text  # the product name is never respelled
    assert not re.search(r"\bmold\b", gb_text.replace(gen.PRODUCT_NAME, ""), re.IGNORECASE)
    assert "mould" in gb_text.lower()
