"""G-7 core purity and the no-clock rule (CLAUDE.md §2.2; spec Math §M.1).

core/ imports only the standard library (never ``homeassistant``) and never reads the
clock: no time, datetime or calendar import, and no call that reads the current time.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[2] / "custom_components" / "dlabs_hygrisk" / "core"
ALLOWED_IMPORTS = {
    "__future__", "math", "dataclasses", "json", "hashlib", "typing", "bisect", "enum",
    "statistics", "collections", "itertools",
}  # fmt: skip
CLOCK_NAMES = {"time", "datetime", "calendar", "zoneinfo"}
CORE_FILES = sorted(CORE.glob("*.py"))


@pytest.mark.parametrize("path", CORE_FILES, ids=lambda p: p.name)
def test_core_imports_stdlib_only(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root != "homeassistant", f"{path.name}: homeassistant import"
                assert root in ALLOWED_IMPORTS, f"{path.name}: import {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            root = (node.module or "").split(".")[0]
            assert root != "homeassistant", f"{path.name}: homeassistant import"
            assert root in ALLOWED_IMPORTS, f"{path.name}: from {node.module} import"


@pytest.mark.parametrize("path", CORE_FILES, ids=lambda p: p.name)
def test_core_never_reads_the_clock(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            assert node.id not in CLOCK_NAMES, f"{path.name}: uses {node.id}"
        if isinstance(node, ast.Attribute):
            assert node.attr not in {"now", "utcnow", "today", "monotonic", "perf_counter"}, (
                f"{path.name}: .{node.attr}"
            )


def test_core_files_present() -> None:
    names = {p.name for p in CORE_FILES}
    assert {
        "__init__.py", "const.py", "psychro.py", "vtt.py", "series.py", "aggregate.py", "freshness.py",
        "surface.py", "verdict.py", "flags.py", "advice.py", "solver.py", "diagnostics.py", "state.py",
    } <= names  # fmt: skip
