#!/usr/bin/env python3
"""Generate translations/en.json and en-GB.json from strings.json (CLAUDE.md §2.11; spec HA §7.17).

strings.json is the source. en.json is fully expanded: any ``[%key:path::to::text%]``
reference is replaced by the text it points to, so en.json has no references.
en-GB.json is en.json with British spelling ("mould", "modelled") in the text values only;
keys are identical. A test (tests/ha/test_translations.py) checks both equal the generated output.

Usage: python script/gen_translations.py [--check]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION = ROOT / "custom_components" / "dlabs_hygrisk"
SRC = INTEGRATION / "strings.json"
DST = INTEGRATION / "translations" / "en.json"
DST_GB = INTEGRATION / "translations" / "en-GB.json"
# Whole words only, case kept; identifiers such as dlabs_hygrisk are never touched.
GB_SPELLING = {"mold": "mould", "modeled": "modelled"}
# The product name is a name, not a word to respell: "Homedial Mold Risk" stays as written.
PRODUCT_NAME = "Homedial Mold Risk"
REF = re.compile(r"\[%key:([a-z0-9_:]+)%\]")


LOCAL_PREFIX = "component::dlabs_hygrisk::"


def _lookup(tree: dict[str, Any], path: str) -> str:
    """Resolve a reference inside this integration's strings (HA's ``component::<domain>::``
    form, so hassfest can resolve it too)."""
    if not path.startswith(LOCAL_PREFIX):
        raise ValueError(f"reference {path} is not local to this integration")
    node: Any = tree
    for part in path.removeprefix(LOCAL_PREFIX).split("::"):
        node = node[part]
    if not isinstance(node, str):
        raise ValueError(f"reference {path} does not point to text")
    return node


def _expand(node: Any, tree: dict[str, Any]) -> Any:
    if isinstance(node, dict):
        return {k: _expand(v, tree) for k, v in node.items()}
    if isinstance(node, str):
        return REF.sub(lambda m: _lookup(tree, m.group(1)), node)
    return node


def generate() -> str:
    tree = json.loads(SRC.read_text(encoding="utf-8"))
    return json.dumps(_expand(tree, tree), indent=2, ensure_ascii=False) + "\n"


def _gb(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        word = m.group(0)
        gb = GB_SPELLING[word.lower()]
        return gb.capitalize() if word[0].isupper() else gb

    def respell(part: str) -> str:
        return re.sub(r"\b(" + "|".join(GB_SPELLING) + r")\b", repl, part, flags=re.IGNORECASE)

    return PRODUCT_NAME.join(respell(part) for part in text.split(PRODUCT_NAME))


def _to_gb(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _to_gb(v) for k, v in node.items()}
    if isinstance(node, str):
        return _gb(node)
    return node


def generate_gb() -> str:
    tree = json.loads(generate())
    return json.dumps(_to_gb(tree), indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    outputs = {DST: generate(), DST_GB: generate_gb()}
    if "--check" in argv:
        stale = [p.name for p, out in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != out]
        if stale:
            print(f"translations out of date ({', '.join(stale)}): run python script/gen_translations.py")
            return 1
        return 0
    for path, out in outputs.items():
        path.write_text(out, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
