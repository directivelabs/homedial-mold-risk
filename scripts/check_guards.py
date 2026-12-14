#!/usr/bin/env python3
"""Static CI guards G-1 to G-8 (spec Test T5 = canonical §M; CLAUDE.md §2).

Usage:
  python scripts/check_guards.py                 # G-2 .. G-8 (every push and PR, forks included)
  python scripts/check_guards.py --g1            # G-1 only; needs the BANNED_STRINGS secret
  python scripts/check_guards.py --release vX.Y.Z  # G-2 .. G-8 plus the release rules (no NIR, version = tag)

Output rules: a failure prints the guard, the file and the line. G-1 never prints the
matched term (or the list), only the file and line.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION = ROOT / "custom_components" / "dlabs_hygrisk"
CORE_CONST = INTEGRATION / "core" / "const.py"
ALLOWLIST = ROOT / ".ci" / "text_allowlist.txt"

# Internal build context: kept only while the repository is private and removed from
# history before it goes public (_private/README_PRIVATE.md). It is the unredacted source
# of the committed copies, so the site-string guard does not scan it.
PRIVATE_DIR = "_private/"
EXAMPLES_DIR = "docs/examples/"


class Findings:
    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, guard: str, path: Path | str, line: int | None, what: str) -> None:
        rel = Path(path).resolve().relative_to(ROOT) if Path(path).is_absolute() else Path(path)
        loc = f"{rel}:{line}" if line else str(rel)
        self.items.append(f"{guard} {loc}: {what}")


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return [ROOT / p for p in out.splitlines() if p]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None  # binary or unreadable: not text, not scanned


def text_targets() -> list[Path]:
    """strings.json and translations/*.json (the shipped UI text)."""
    out = []
    if (INTEGRATION / "strings.json").exists():
        out.append(INTEGRATION / "strings.json")
    out += sorted((INTEGRATION / "translations").glob("*.json")) if (INTEGRATION / "translations").exists() else []
    return out


# --- G-1 site strings (secret list) ---------------------------------------------------


def g1(findings: Findings, banned_env: str | None, files: Iterable[Path] | None = None, root: Path = ROOT) -> None:
    if banned_env is None or not banned_env.strip():
        findings.add(
            "G-1",
            "(repository settings)",
            None,
            "the repository secret BANNED_STRINGS is missing or empty. Add it under Settings > Secrets and "
            "variables > Actions: one distinctive site string per line (town, street, room names, site IDs, "
            "the owner's personal name).",
        )
        return
    terms = [t.strip() for t in banned_env.splitlines() if t.strip()]
    patterns = [re.compile(r"(?<![\w])" + re.escape(t) + r"(?![\w])") for t in terms]
    for path in files if files is not None else tracked_files():
        rel = path.relative_to(root).as_posix()
        if rel.startswith(EXAMPLES_DIR) or rel.startswith(PRIVATE_DIR):
            continue
        text = read_text(path)
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if any(p.search(line) for p in patterns):
                findings.add("G-1", rel, n, "banned site string (term not printed)")


# --- G-2 entity IDs --------------------------------------------------------------------

ENTITY_RE = re.compile(
    r"[\"'](sensor|binary_sensor|weather|climate|humidifier|switch|fan|input_boolean|input_number)\.([a-z0-9_]+)[\"']"
)


def g2(findings: Findings) -> None:
    paths = list(INTEGRATION.rglob("*")) + list((ROOT / "tests").rglob("*")) + [ROOT / "README.md"]
    for path in paths:
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        text = read_text(path)
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for m in ENTITY_RE.finditer(line):
                if not m.group(2).startswith("mw_test_"):
                    findings.add("G-2", path, n, "hard-coded entity ID")


# --- G-3 calendar, G-3b season words, G-3c climate zones --------------------------------

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
G3_RE = re.compile(r"\.month\b|\btm_mon\b|\bisocalendar\b|(strftime|strptime)\([^)]*%[mbB]")
MONTH_LITERAL_RE = re.compile(rf"\b({MONTHS})\b")
SEASON_RE = re.compile(r"\b(summer|winter|spring|autumn)\b", re.IGNORECASE)
ZONE_RE = re.compile(r"\b[1-8][ABC]\b")


def _py_files() -> list[Path]:
    return [p for p in INTEGRATION.rglob("*.py") if "__pycache__" not in p.parts]


def g3(findings: Findings) -> None:
    for path in _py_files():
        text = read_text(path) or ""
        for n, line in enumerate(text.splitlines(), 1):
            if G3_RE.search(line):
                findings.add("G-3", path, n, "calendar logic")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and MONTH_LITERAL_RE.search(node.value):
                findings.add("G-3", path, node.lineno, "month name in a string literal")
    for path in text_targets():
        for n, line in enumerate((read_text(path) or "").splitlines(), 1):
            if SEASON_RE.search(line):
                findings.add("G-3b", path, n, "season word")
    for path in _py_files() + text_targets():
        for n, line in enumerate((read_text(path) or "").splitlines(), 1):
            for m in ZONE_RE.finditer(line):
                window = line[max(0, m.start() - 20) : m.end() + 20].lower()
                if "zone" in window:
                    findings.add("G-3c", path, n, "climate zone")


# --- G-4 units in UI text ----------------------------------------------------------------

G4_RE = re.compile(r"\d\s*°\s*[CF]")
G4_ALLOWED_KEYS = ("selector.agency_reference.options.ashrae_pd",)


def _flatten(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _flatten(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(obj, str):
        yield prefix, obj


def g4(findings: Findings) -> None:
    for path in text_targets():
        data = json.loads(read_text(path) or "{}")
        for key, value in _flatten(data):
            if G4_RE.search(value) and not key.startswith(G4_ALLOWED_KEYS) and "salt" not in key:
                findings.add("G-4", path, None, f"temperature value in text at key {key}")


# --- G-5 claim words ------------------------------------------------------------------------

G5_RE = re.compile(r"\b(safe|unsafe|healthy|toxic|detects?|guarantee[sd]?|compliant)\b", re.IGNORECASE)


def load_allowlist() -> set[tuple[str, int]]:
    allowed: set[tuple[str, int]] = set()
    if not ALLOWLIST.exists():
        return allowed
    for raw in ALLOWLIST.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        loc, _, reason = line.partition(" ")
        file_, _, num = loc.rpartition(":")
        if not reason.strip():
            raise SystemExit(f".ci/text_allowlist.txt: entry without a reason: {line}")
        allowed.add((file_, int(num)))
    return allowed


def g5_targets() -> list[Path]:
    out = [*text_targets()]
    for name in ("README.md", "NOTICE", "info.md"):
        if (ROOT / name).exists():
            out.append(ROOT / name)
    out += [p for p in sorted((ROOT / "docs").rglob("*")) if p.is_file() and EXAMPLES_DIR not in p.as_posix()]
    return out


def g5(findings: Findings) -> None:
    allowed = load_allowlist()
    for path in g5_targets():
        rel = path.relative_to(ROOT).as_posix()
        text = read_text(path)
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if G5_RE.search(line) and (rel, n) not in allowed:
                findings.add("G-5", path, n, f"claim word '{G5_RE.search(line).group(0)}' (review, then allowlist)")
    en = INTEGRATION / "translations" / "en.json"
    if en.exists():
        for n, line in enumerate((read_text(en) or "").splitlines(), 1):
            if re.search(r"\bmould\b", line, re.IGNORECASE):
                findings.add("G-5", en, n, "'mould' in en.json (US spelling)")


# --- G-6 numbers and Param completeness -----------------------------------------------------

ALLOWED_LITERALS = {0, 1, 100}


def _index_constants(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            for sub in ast.walk(node.slice):
                if isinstance(sub, ast.Constant):
                    ids.add(id(sub))
    return ids


def g6(findings: Findings, release: bool) -> None:
    for path in _py_files():
        if path == CORE_CONST:
            continue
        tree = ast.parse(read_text(path) or "")
        indices = _index_constants(tree)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, (int, float, complex))
                and not isinstance(node.value, bool)
                and node.value not in ALLOWED_LITERALS
                and id(node) not in indices
            ):
                findings.add("G-6", path, node.lineno, f"numeric literal {node.value!r} outside core/const.py")
    const = _load_core_const()

    for name, p in const.all_params().items():
        problems = []
        if p.label not in const.LABELS:
            problems.append(f"label {p.label!r}")
        if not (p.unit and p.source and p.edition and p.locator and p.why):
            problems.append("missing unit/source/edition/locator/why")
        if p.label in ("PROVEN", "INFERRED") and not p.claims:
            problems.append("no claim ID")
        if p.label == "DP" and (p.allowed is None or not p.decision):
            problems.append("DP without allowed range or decision ID")
        if release and p.label == "NIR":
            problems.append("NIR label fails the release")
        for prob in problems:
            findings.add("G-6", CORE_CONST, None, f"{name}: {prob}")


def _load_core_const():
    """Import core/const.py without running the integration's __init__ (no HA needed)."""
    import importlib
    import types

    sys.path.insert(0, str(ROOT))
    if "custom_components.dlabs_hygrisk" not in sys.modules:
        pkg = types.ModuleType("custom_components.dlabs_hygrisk")
        pkg.__path__ = [str(INTEGRATION)]
        sys.modules["custom_components.dlabs_hygrisk"] = pkg
    return importlib.import_module("custom_components.dlabs_hygrisk.core.const")


# --- G-7 core purity -----------------------------------------------------------------------


def g7(findings: Findings) -> None:
    for path in (INTEGRATION / "core").glob("*.py"):
        for node in ast.walk(ast.parse(read_text(path) or "")):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module or ""]
            if any(m.split(".")[0] == "homeassistant" for m in mods):
                findings.add("G-7", path, node.lineno, "homeassistant import in core/")


# --- G-8 manifest / HACS -------------------------------------------------------------------

MANIFEST_REQUIRED = ("domain", "name", "version", "documentation", "issue_tracker", "codeowners")


def g8(findings: Findings, tag: str | None) -> None:
    mpath = INTEGRATION / "manifest.json"
    manifest = json.loads(read_text(mpath) or "{}")
    for key in MANIFEST_REQUIRED:
        if not manifest.get(key):
            findings.add("G-8", mpath, None, f"missing '{key}'")
    keys = list(manifest)
    if keys[:2] != ["domain", "name"] or keys[2:] != sorted(keys[2:]):
        findings.add("G-8", mpath, None, "key order must be domain, name, then alphabetical")
    if manifest.get("config_flow") is not True:
        findings.add("G-8", mpath, None, "config_flow must be true")
    if not manifest.get("iot_class"):
        findings.add("G-8", mpath, None, "missing iot_class")
    if tag is not None and manifest.get("version") != tag.removeprefix("v"):
        findings.add("G-8", mpath, None, "manifest version does not match the release tag")
    hpath = ROOT / "hacs.json"
    hacs = json.loads(read_text(hpath) or "{}") if hpath.exists() else {}
    if hacs.get("name") != "Homedial Mold Risk" or hacs.get("homeassistant") != "2025.11.0":
        findings.add("G-8", hpath, None, 'hacs.json needs name and homeassistant "2025.11.0"')
    if "country" in hacs:
        findings.add("G-8", hpath, None, "country must not be set (community scope, D-21)")
    if not (INTEGRATION / "brand" / "icon.png").exists():
        findings.add("G-8", INTEGRATION / "brand", None, "brand/icon.png is missing")
    readme = read_text(ROOT / "README.md") or ""
    if not re.search(r"!\[[^\]]*\]\([^)]+\)|<img\s", readme):
        findings.add("G-8", ROOT / "README.md", None, "README needs at least one image (HACS images check)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--g1", action="store_true", help="run G-1 only (reads the BANNED_STRINGS environment variable)")
    ap.add_argument("--release", metavar="TAG", help="release mode: NIR fails and the manifest version must equal TAG")
    args = ap.parse_args(argv)

    findings = Findings()
    if args.g1:
        g1(findings, os.environ.get("BANNED_STRINGS"))
    else:
        g2(findings)
        g3(findings)
        g4(findings)
        g5(findings)
        g6(findings, release=args.release is not None)
        g7(findings)
        g8(findings, args.release)

    for item in findings.items:
        print(item)
    if findings.items:
        print(f"FAILED: {len(findings.items)} finding(s).")
        return 1
    print("Guards passed." if not args.g1 else "G-1 passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
