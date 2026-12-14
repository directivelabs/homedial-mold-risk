"""tools/replay.py: read-only replay of a recorder database copy or a CSV export through the
core (spec Test T4 parity rule, T8 Stage A). Synthetic, generic data only (``mw_test_``)."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from custom_components.dlabs_hygrisk.core import const as c
from custom_components.dlabs_hygrisk.core import series
from custom_components.dlabs_hygrisk.core.psychro import vapor_pressure
from custom_components.dlabs_hygrisk.core.state import CoreSpaceState
from custom_components.dlabs_hygrisk.core.surface import SpaceConfig
from custom_components.dlabs_hygrisk.core.vtt import CLASSES

from .conftest import RH_AIR, T_AIR

ROOT = Path(__file__).resolve().parents[2]
T0 = datetime(2026, 1, 5, tzinfo=UTC).timestamp()  # an hour boundary
HOUR = c.HOUR_S.value
STEP = HOUR / 6  # a report every 10 minutes
HOURS = 6
T_C, RH = 25.0, 92.0


def _tool():
    spec = importlib.util.spec_from_file_location("replay", ROOT / "tools" / "replay.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["replay"] = module  # dataclasses resolve their module by name
    spec.loader.exec_module(module)
    return module


def _config(tmp_path: Path, units: dict[str, str] | None = None) -> Path:
    cfg = {
        "site": {},
        "space": {
            "space_type": "room",
            "exterior_surface": "no",
            "ground_contact": "none",
            "air_temperature": T_AIR,
            "air_humidity": RH_AIR,
        },
    }
    if units is not None:
        cfg["units"] = units
    path = tmp_path / "space.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    return path


def _make_db(path: Path, rows: dict[str, list[tuple[float, float | None, str, dict]]], runs=None) -> None:
    """The recorder tables the tool reads (schema subset)."""
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE states_meta (metadata_id INTEGER PRIMARY KEY, entity_id TEXT);
        CREATE TABLE state_attributes (attributes_id INTEGER PRIMARY KEY, shared_attrs TEXT);
        CREATE TABLE states (state_id INTEGER PRIMARY KEY, metadata_id INTEGER, attributes_id INTEGER,
            state TEXT, last_updated_ts REAL, last_reported_ts REAL, last_changed_ts REAL);
        CREATE TABLE recorder_runs (run_id INTEGER PRIMARY KEY, start TEXT, "end" TEXT,
            closed_incorrect BOOLEAN DEFAULT 0);
        """
    )
    for meta_id, (entity_id, recs) in enumerate(rows.items(), start=1):
        con.execute("INSERT INTO states_meta VALUES (?, ?)", (meta_id, entity_id))
        for lu, lr, state, attrs in recs:
            cur = con.execute("INSERT INTO state_attributes (shared_attrs) VALUES (?)", (json.dumps(attrs),))
            con.execute(
                "INSERT INTO states (metadata_id, attributes_id, state, last_updated_ts, last_reported_ts, "
                "last_changed_ts) VALUES (?, ?, ?, ?, ?, NULL)",
                (meta_id, cur.lastrowid, state, lu, lr),
            )
    for run in runs or []:
        start, end, *crashed = run
        con.execute(
            'INSERT INTO recorder_runs (start, "end", closed_incorrect) VALUES (?, ?, ?)',
            (start, end, int(bool(crashed and crashed[0]))),
        )
    con.commit()
    con.close()


def _steady(unit_t: str = "°C", t: float = T_C) -> dict[str, list[tuple[float, float | None, str, dict]]]:
    times = [T0 + i * STEP for i in range(HOURS * 6 + 1)]
    return {
        T_AIR: [(ts, None, str(t), {"unit_of_measurement": unit_t}) for ts in times],
        RH_AIR: [(ts, None, str(RH), {"unit_of_measurement": "%"}) for ts in times],
    }


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _expected_m_l(hours: int) -> list[float]:
    """The core alone, fed the same hourly means (interior room: E = L)."""
    st = CoreSpaceState()
    params = series.SpaceParams(cfg=SpaceConfig("room", "none", "no"), cls=CLASSES["sensitive"])
    out = []
    for h in range(hours):
        inp = series.HourInputs(hour=int(T0 // HOUR) + h, air_valid=True, ti=T_C, e=vapor_pressure(T_C, RH))
        out.append(series.advance_hour(st, inp, params).m_l)
    return out


def test_db_replay_matches_the_core_and_is_read_only(tmp_path: Path) -> None:
    db = tmp_path / "recorder_copy.db"
    _make_db(db, _steady())
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    out = tmp_path / "results.csv"
    assert _tool().main(["--input", str(db), "--config", str(_config(tmp_path)), "--out", str(out)]) == 0
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before
    rows = _read(out)
    assert len(rows) == HOURS
    assert all(r["ambiguous"] == "0" and r["air_valid"] == "1" for r in rows)
    for row, want in zip(rows, _expected_m_l(HOURS), strict=True):
        assert float(row["m_l"]) == pytest.approx(want, abs=1e-12)
    assert float(rows[-1]["m_l"]) > 0.0


def test_unit_identity_fahrenheit_and_kelvin(tmp_path: Path) -> None:
    """The tool reads units with the integration's own converter (CLAUDE.md §2.5)."""
    results = []
    for unit, t in (("°C", T_C), ("°F", T_C * 9 / 5 + 32), ("K", T_C + 273.15)):
        db = tmp_path / f"r_{unit.strip('°')}.db"
        _make_db(db, _steady(unit, t))
        out = tmp_path / f"o_{unit.strip('°')}.csv"
        _tool().main(["--input", str(db), "--config", str(_config(tmp_path)), "--out", str(out)])
        results.append([float(r["m_l"]) for r in _read(out)])
    for other in results[1:]:
        assert other == pytest.approx(results[0], abs=1e-9)


def test_stop_pauses_and_last_row_before_stop_is_ambiguous(tmp_path: Path) -> None:
    """HA down for two hours: those hours stay paused (no M change); the hours that depend on
    the last row before the stop (last_reported unknown) are ambiguous (category 1)."""
    rows = _steady()
    down_from, down_to = T0 + 2 * HOUR, T0 + 4 * HOUR
    for key in rows:
        rows[key] = [r for r in rows[key] if not down_from <= r[0] < down_to]
    iso = lambda ts: datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731
    db = tmp_path / "r.db"
    _make_db(db, rows, runs=[(iso(T0 - HOUR), iso(down_from)), (iso(down_to), None)])
    out = tmp_path / "o.csv"
    _tool().main(["--input", str(db), "--config", str(_config(tmp_path)), "--out", str(out)])
    by_hour = {r["hour_utc"]: r for r in _read(out)}
    h = lambda k: datetime.fromtimestamp(T0 + k * HOUR, UTC).isoformat()  # noqa: E731
    assert by_hour[h(2)]["air_valid"] == "0" and by_hour[h(3)]["air_valid"] == "0"
    assert by_hour[h(2)]["m_l"] == ""  # gaps pause: no M, never 0
    assert by_hour[h(1)]["ambiguous"] == "1"
    assert by_hour[h(0)]["ambiguous"] == "0"
    assert by_hour[h(5)]["ambiguous"] == "0"


def test_crash_closed_run_stops_at_the_last_recorded_row(tmp_path: Path) -> None:
    """After a crash the recorder closes the old run at the restart time (closed_incorrect;
    O-33). The replay stops that run at its last recorded row instead, so the hours with HA
    down stay paused as they did live (CLAUDE.md §3 Time), never fresh up to the stale limit."""
    rows = _steady()
    crash, restart = T0 + 2 * HOUR, T0 + 4 * HOUR
    for key in rows:
        rows[key] = [r for r in rows[key] if not crash < r[0] < restart]
    iso = lambda ts: datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731
    db = tmp_path / "r.db"
    _make_db(db, rows, runs=[(iso(T0 - HOUR), iso(restart), True), (iso(restart), None)])
    out = tmp_path / "o.csv"
    _tool().main(["--input", str(db), "--config", str(_config(tmp_path)), "--out", str(out)])
    by_hour = {r["hour_utc"]: r for r in _read(out)}
    h = lambda k: datetime.fromtimestamp(T0 + k * HOUR, UTC).isoformat()  # noqa: E731
    assert by_hour[h(1)]["air_valid"] == "1"
    assert by_hour[h(2)]["air_valid"] == "0" and by_hour[h(3)]["air_valid"] == "0"
    assert by_hour[h(2)]["m_l"] == ""
    assert by_hour[h(4)]["air_valid"] == "1"
    # The crash time is known only between the last row and the restart: never compared.
    assert by_hour[h(2)]["ambiguous"] == "1" and by_hour[h(3)]["ambiguous"] == "1"
    assert by_hour[h(5)]["ambiguous"] == "0"


def test_long_silent_rereport_is_ambiguous(tmp_path: Path) -> None:
    """Category 3: a row whose last_reported_ts − last_updated exceeds the stale limit."""
    late = T0 + HOURS * HOUR
    rows = {
        T_AIR: [(T0, late, str(T_C), {"unit_of_measurement": "°C"})],
        RH_AIR: [(T0, late, str(RH), {"unit_of_measurement": "%"})],
    }
    db = tmp_path / "r.db"
    _make_db(db, rows)
    out = tmp_path / "o.csv"
    _tool().main(["--input", str(db), "--config", str(_config(tmp_path)), "--out", str(out)])
    flagged = [r["ambiguous"] for r in _read(out)]
    stale_h = int(c.STALE_SENSOR_S.value // HOUR)
    assert flagged[:stale_h] == ["0"] * stale_h
    assert set(flagged[stale_h:]) == {"1"}


def test_csv_every_hour_ambiguous_and_stale_gaps_marked(tmp_path: Path) -> None:
    export = tmp_path / "export.csv"
    with export.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["entity_id", "state", "last_changed"])
        for ts, _, state, _ in _steady()[T_AIR]:
            w.writerow([T_AIR, state, datetime.fromtimestamp(ts, UTC).isoformat()])
        # RH: one row, then silence longer than the stale limit, then rows again.
        resume = T0 + c.STALE_SENSOR_S.value + 2 * HOUR
        for ts in (T0, resume, T0 + HOURS * HOUR):
            w.writerow([RH_AIR, str(RH), datetime.fromtimestamp(ts, UTC).isoformat()])
    units = {T_AIR: "°C", RH_AIR: "%"}
    out = tmp_path / "o.csv"
    _tool().main(["--input", str(export), "--config", str(_config(tmp_path, units)), "--out", str(out)])
    rows = _read(out)
    assert rows and all(r["ambiguous"] == "1" for r in rows)
    assert any(r["stale_ambiguous"] == "1" for r in rows)
    assert rows[0]["stale_ambiguous"] == "0"


def test_csv_needs_units(tmp_path: Path) -> None:
    export = tmp_path / "export.csv"
    export.write_text("entity_id,state,last_changed\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="no units"):
        _tool().main(["--input", str(export), "--config", str(_config(tmp_path)), "--out", str(tmp_path / "o.csv")])
