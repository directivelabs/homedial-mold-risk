"""Verdict truth table (Test T3.5): exhaustive over the dimension list, generated, not sampled.

- Which series exist comes from ``reference_impl.availability()``; combinations it rules out
  are skipped and counted, never tested.
- M_E and M_C reach ``core.verdict.verdict`` only through ``glue_verdict_inputs`` (canonical §B):
  a stored M from an earlier hour is passed in every "no valid method this hour" and every
  partial / collapsed / unavailable C case, and must never reach the verdict.
- Expected results come from ``reference_impl.ref_verdict`` (T3.5 precedence list).
- ``verdict_cases.csv`` holds the hand-written rows (V40, V-1 to V-13, glue and not_sure rows).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
import reference_impl as ref

from custom_components.dlabs_hygrisk.core import verdict
from custom_components.dlabs_hygrisk.core.surface import SpaceConfig

BAND_REPS = (0.5, 1.5, 2.5, 3.5)  # one value inside each band (interior scheme)
SHIFTED_REPS = (1.5, 2.5, 3.5, 4.5)
SHIFT_TYPES = ("crawl_space", "attic", "garage")  # V-10: the shifted option exists only here
STORED = 2.75  # a stored M from an earlier hour; must never decide a verdict


def _kind(space: ref.RefSpace) -> verdict.SpaceKind:
    return verdict.space_kind(SpaceConfig(space.space_type, space.ground_contact, space.exterior_surface))


def _cfg(space: ref.RefSpace) -> SpaceConfig:
    return SpaceConfig(space.space_type, space.ground_contact, space.exterior_surface)


def _cases():
    """Yield (space, probe_valid, shifted, m_l, m_e_in, e_method, m_c_in, c_status, avail)."""
    for space in ref.ref_spaces():
        for probe in (False, True):
            for tg in (False, True):
                for outdoor in ("colder", "not_colder", "absent"):
                    avail = ref.availability(space, probe, tg, outdoor)
                    shifts = (False, True) if space.space_type in SHIFT_TYPES else (False,)
                    for shifted in shifts:
                        reps = SHIFTED_REPS if shifted else BAND_REPS
                        e_options = [(m, meth) for meth in sorted(avail.e_methods) for m in reps]
                        e_options.append((STORED, None))  # stored M_E, no valid method this hour
                        c_options = [(m, "full") for m in reps] if "full" in avail.c_states else []
                        c_options += [(STORED, st) for st in sorted(avail.c_states - {"full"})]
                        if not avail.c_states:
                            c_options.append((None, "unavailable"))  # interior room: no C at all
                        for m_l in reps:
                            for m_e, meth in e_options:
                                for m_c, st in c_options:
                                    yield space, probe, shifted, m_l, m_e, meth, m_c, st, avail


def test_generated_table_matches_reference() -> None:
    n = 0
    for space, probe, shifted, m_l, m_e_in, meth, m_c_in, st, _avail in _cases():
        m_e, m_c = verdict.glue_verdict_inputs(m_e_in, meth, m_c_in, st)
        got = verdict.verdict(
            m_l, m_e, m_c, probe, meth, _kind(space), shifted, interior_room=_cfg(space).is_interior_room
        )
        want = ref.ref_verdict(space, m_l, m_e, m_c, probe, meth, shifted)
        assert (got.state, got.qualifier, got.band_source) == want, (space, probe, m_l, m_e_in, meth, m_c_in, st)
        n += 1
    # 37 configurations x probe x T_g x outdoor x band scheme x band(L) x allowed E x allowed C.
    assert n == 21_144


def test_ruled_out_combinations_are_counted() -> None:
    """Combinations availability() rules out are counted, not tested (T3.5)."""
    raw_e = {"measured", "calibrated", "design", "room_air", "none"}  # "none": no E this hour
    raw_c = {"full", "partial", "collapsed", "unavailable"}
    skipped = tested = 0
    for space in ref.ref_spaces():
        for probe in (False, True):
            for tg in (False, True):
                for outdoor in ("colder", "not_colder", "absent"):
                    avail = ref.availability(space, probe, tg, outdoor)
                    allowed = (len(avail.e_methods) + 1) * max(1, len(avail.c_states))
                    tested += allowed
                    skipped += len(raw_e) * len(raw_c) - allowed
    assert (tested, skipped) == (TESTED_SERIES_COMBOS, SKIPPED_SERIES_COMBOS)


TESTED_SERIES_COMBOS = 1062  # (E option incl. none) x C state, over all configurations
SKIPPED_SERIES_COMBOS = 7818


def test_air_invalid_is_unavailable_for_every_space() -> None:
    for space in ref.ref_spaces():
        for probe in (False, True):
            got = verdict.verdict(None, 1.5, 1.5, probe, "measured" if probe else None, _kind(space))
            assert (got.state, got.qualifier, got.band_source) == ("unavailable", None, None)


def test_stored_m_never_reaches_the_verdict() -> None:
    """V-12: the glue passes None for a stored M_E without a valid method this hour and for
    any C that is not full this hour, whatever the stored value."""
    for st in ("partial", "collapsed", "paused", "unavailable"):
        assert verdict.glue_verdict_inputs(STORED, None, STORED, st) == (None, None)
    assert verdict.glue_verdict_inputs(STORED, "design", STORED, "full") == (STORED, STORED)


def test_guarantees_hold_over_the_table() -> None:
    """CLAUDE.md §2.10: never low from room air alone in a ground-coupled space; never low in an
    attic without a valid probe; never low in an exterior-surface room with no outdoor source
    and no valid probe."""
    for space in ref.ref_spaces():
        kind = _kind(space)
        for m_l in BAND_REPS:
            if space.ground_coupled:
                assert verdict.verdict(m_l, None, None, False, None, kind).state != "low"
            if space.space_type == "attic":
                for m_c in (*BAND_REPS, None):
                    assert verdict.verdict(m_l, None, m_c, False, None, kind).state != "low"
            if space.exterior_surface_room:
                # No outdoor source, no valid probe: no E and no C this hour (D-05).
                assert verdict.verdict(m_l, None, None, False, None, kind).state != "low"


def test_availability_rules_out_impossible_series() -> None:
    """T3.5 examples of skipped combinations."""
    crawl = ref.RefSpace("crawl_space", crawl_type="vented")
    assert ref.availability(crawl, False, True, "colder").e_methods == frozenset()
    below = ref.RefSpace("below_grade")
    assert ref.availability(below, False, False, "colder").c_states == {"unavailable"}
    interior = ref.RefSpace("room", "no", "none")
    assert ref.availability(interior, False, True, "colder").e_methods == {"room_air"}
    for gc in ("below_grade", "slab", "not_sure"):
        for ext in ("yes", "no", "not_sure"):
            assert ref.availability(ref.RefSpace("room", ext, gc), False, True, "colder").e_methods == frozenset()


# --- Hand-written, human-reviewed rows (TP) ------------------------------------------------

CSV_PATH = Path(__file__).with_name("verdict_cases.csv")


def _opt(v: str) -> float | None:
    return None if v == "" else float(v)


def _rows() -> list[dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if not r["id"].startswith("#")]


@pytest.mark.parametrize("row", _rows(), ids=lambda r: r["id"])
def test_verdict_cases_csv(row: dict[str, str]) -> None:
    space = ref.RefSpace(row["space_type"], row["exterior_surface"] or "no", row["ground_contact"] or "none")
    probe = row["probe_valid"] == "1"
    meth = row["e_method"] or None
    shifted = row["shifted"] == "1"
    m_e, m_c = verdict.glue_verdict_inputs(_opt(row["m_e"]), meth, _opt(row["m_c"]), row["c_status"])
    got = verdict.verdict(
        _opt(row["m_l"]), m_e, m_c, probe, meth, _kind(space), shifted, interior_room=_cfg(space).is_interior_room
    )
    want = (row["state"], row["qualifier"] or None, row["band_source"] or None)
    assert (got.state, got.qualifier, got.band_source) == want
    assert ref.ref_verdict(space, _opt(row["m_l"]), m_e, m_c, probe, meth, shifted) == want
    if row["reason"]:
        assert str(got.reason) == row["reason"]


def test_csv_covers_the_listed_cases() -> None:
    ids = {r["id"] for r in _rows()}
    assert len(ids) >= 70
    for v in range(1, 14):
        if v == 3:
            continue  # V-3 is the absence of a branch: test_no_third_branch below
        assert any(i.startswith(f"V-{v}.") or i == f"V-{v}" for i in ids), v


def test_no_third_branch() -> None:
    """V-3: no reachable band pair hits a "bands differ and band(C) = low" rule; the verdict
    then equals the at_least / uncertain branches over the whole grid."""
    crawl = ref.RefSpace("crawl_space", crawl_type="vented")
    kind = _kind(crawl)
    grid = (0.0, 0.5, 1.0, 1.0001, 1.5, 2.0, 2.0001, 2.5, 3.0, 3.0001, 3.5, 6.0)
    for m_l in grid:
        for m_c in grid:
            got = verdict.verdict(m_l, None, m_c, False, None, kind)
            if verdict.band(m_l) != verdict.band(m_c) and verdict.band(m_c) == "low":
                assert got.qualifier == "at_least"  # band(L) ≥ watch is forced by C ≤ L ranks
