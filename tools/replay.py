#!/usr/bin/env python3
"""Replay recorded sensor history through the pure core (spec Test T4, T8 Stage A; read-only).

Validation tool only. It never writes to Home Assistant or to the input file: a recorder
database is opened read-only (``mode=ro``), and the output is a new CSV, one row per UTC hour.

Inputs
- A **copy** of the recorder database (SQLite). Preferred: rows carry ``last_reported_ts``
  and units, and HA runs come from ``recorder_runs`` (each run's end is a stop).
- A history CSV export (``entity_id,state,last_changed``) when no database copy exists. It
  has no units and no ``last_reported``: the config must give each entity's unit, and every
  hour is ambiguous (Math §M.13 category 2; ledger C-16). For the report only, hours where
  an input went longer than its stale limit without a row are also marked stale-ambiguous;
  this marking does not narrow the ambiguous set.

Config (YAML, or JSON): the site and one space, with the same keys the config flow stores::

    site:            # config-entry data and options (all optional)
      outdoor_temperature: sensor.example_outdoor_temperature
      ground_reference: 10.0          # °C
      stale_sensor: 7200              # s
    space:           # space subentry data (space_type, air_temperature and air_humidity required)
      space_type: room
      exterior_surface: "no"
      ground_contact: none
      air_temperature: sensor.example_air_temperature
      air_humidity: sensor.example_air_humidity
    units:           # CSV only: the unit of every entity (°C, °F, K or %)
      sensor.example_air_temperature: °C

Same code as live
- Readings go through the integration's own readers (unit conversion with HA's
  ``TemperatureConverter``, plausibility ranges, RH offset) and parameter builder.
- Freshness, hourly means, hour close and the model are the core's (``core/freshness.py``,
  ``core/aggregate.py``, ``core/series.py``). Reports are built as the recorder backfill
  builds them (``history.py``): a row is a report at ``last_updated`` and again at its
  ``last_reported`` time, re-reported every stale limit in between.

Not replayed (columns that depend on them can differ from live; M_L, M_E and M_C do not
depend on them unless the space uses them)
- duct probe, wood moisture, equipment entity, outdoor humidity, the sun entity (calibration
  night-only sampling sees "unknown"), and a linked room above;
- the startup-read timing after a restart uses the recorder run start as "HA started".

The hour that holds the last row is not output: the export ends inside it.

Requires Home Assistant to be importable (the ``requirements_test_ha.txt`` environment).

Usage::

    python tools/replay.py --input recorder_copy.db --config space.yaml --out results.csv
    python tools/replay.py --input export.csv --config space.yaml --out results.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from homeassistant.core import State  # noqa: E402

from custom_components.dlabs_hygrisk import coordinator as glue  # noqa: E402
from custom_components.dlabs_hygrisk.const import (  # noqa: E402
    CONF_CALIBRATED_F,
    CONF_FROZEN_OVERRIDE,
    CONF_GROUND_REFERENCE,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PROBE,
    CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE,
    CONF_RH_OFFSET,
    CONF_STALE_SENSOR_OVERRIDE,
    OPT_FROZEN,
    OPT_PROBE_FROZEN_MOVEMENT,
    OPT_STALE_OUTDOOR,
    OPT_STALE_SENSOR,
)
from custom_components.dlabs_hygrisk.core import const as c  # noqa: E402
from custom_components.dlabs_hygrisk.core import freshness as fr  # noqa: E402
from custom_components.dlabs_hygrisk.core import series  # noqa: E402
from custom_components.dlabs_hygrisk.core.aggregate import (  # noqa: E402
    HourAccumulator,
    ScalarAccumulator,
    backfill_ambiguous_spans,
    hour_index,
    hour_start,
)
from custom_components.dlabs_hygrisk.core.state import CoreSpaceState, SiteState  # noqa: E402
from custom_components.dlabs_hygrisk.core.surface import t_ref  # noqa: E402

AIR_T, AIR_RH, PROBE, OUTDOOR_T = "air_t", "air_rh", "probe", "outdoor_t"

COLUMNS = (
    "hour_utc",
    "ambiguous",
    "stale_ambiguous",
    "air_valid",
    "air_temperature",
    "air_humidity",
    "m_l",
    "m_e",
    "m_c",
    "c_status",
    "mold_index",
    "index_series",
    "verdict",
    "qualifier",
    "band_source",
    "confidence",
    "surface_method",
    "surface_temperature",
    "surface_humidity",
    "flags",
)


@dataclass(frozen=True)
class Row:
    """One recorded state: (last_updated, last_reported or None, state object)."""

    lu: float
    lr: float | None
    state: State


@dataclass
class History:
    rows: dict[str, list[Row]]
    runs: list[tuple[float, float | None]] = field(default_factory=list)  # (start, end) per HA run
    crash_spans: list[tuple[float, float]] = field(default_factory=list)  # (estimated stop, restart)
    from_csv: bool = False


# --- reading inputs ---------------------------------------------------------------------------


def load_config(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    import yaml  # Home Assistant depends on PyYAML

    return yaml.safe_load(text)


def _ts(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)  # the recorder stores UTC
    return dt.timestamp()


def read_db(path: Path, entities: list[str]) -> History:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rows: dict[str, list[Row]] = {}
        for entity_id in entities:
            weather = entity_id.startswith("weather.")
            # Sensors: state changes only (the recorder's state_changes_during_period);
            # weather: every row, because a temperature change is attribute-only.
            where = "" if weather else "AND (s.last_changed_ts IS NULL OR s.last_changed_ts = s.last_updated_ts)"
            cur = con.execute(
                "SELECT s.state, s.last_updated_ts, s.last_reported_ts, a.shared_attrs "
                "FROM states s JOIN states_meta m ON s.metadata_id = m.metadata_id "
                "LEFT JOIN state_attributes a ON s.attributes_id = a.attributes_id "
                f"WHERE m.entity_id = ? {where} ORDER BY s.last_updated_ts",
                (entity_id,),
            )
            out: list[Row] = []
            for state, lu, lr, attrs in cur:
                attributes = json.loads(attrs) if attrs else {}
                st = State(entity_id, state if state is not None else "unknown", attributes)
                out.append(Row(float(lu), float(lr) if lr is not None else None, st))
            rows[entity_id] = out
        runs, crash_spans = _read_runs(con)
        return History(rows, runs, crash_spans)
    finally:
        con.close()


def _read_runs(con: sqlite3.Connection) -> tuple[list[tuple[float, float | None]], list[tuple[float, float]]]:
    """HA runs as (start, stop). A run the recorder closed after a crash (``closed_incorrect``)
    has its end set to the next start, not the crash time (O-33; HA 2025.11.0
    ``recorder.util.end_incomplete_runs``). Its stop is the last row the recorder wrote in that
    run instead, so the hours with HA down stay paused as they did live. The true crash time is
    known only to lie between that row and the restart, so that span is ambiguous."""
    try:
        runs = con.execute('SELECT start, "end", closed_incorrect FROM recorder_runs ORDER BY start').fetchall()
    except sqlite3.OperationalError:  # an older schema without closed_incorrect
        runs = [(a, b, 0) for a, b in con.execute('SELECT start, "end" FROM recorder_runs ORDER BY start')]
    out: list[tuple[float, float | None]] = []
    crash_spans: list[tuple[float, float]] = []
    for a, b, crashed in runs:
        start, end = _ts(a), _ts(b)
        if start is None:
            continue
        if crashed and end is not None:
            (last,) = con.execute(
                "SELECT MAX(MAX(last_updated_ts, COALESCE(last_reported_ts, last_updated_ts))) FROM states "
                "WHERE last_updated_ts >= ? AND last_updated_ts < ?",
                (start, end),
            ).fetchone()
            restart = end
            end = start if last is None else min(float(last), restart)
            crash_spans.append((end, restart))
        out.append((start, end))
    return out, crash_spans


def read_csv(path: Path, entities: list[str], units: dict[str, str]) -> History:
    for entity_id in entities:
        if entity_id.startswith("weather."):
            raise SystemExit(f"{entity_id}: a CSV export has no weather temperature; use a database copy")
        if entity_id not in units:
            raise SystemExit(f"{entity_id}: a CSV export has no units; add it under 'units' in the config")
    rows: dict[str, list[Row]] = {e: [] for e in entities}
    with path.open(encoding="utf-8", newline="") as fh:
        for rec in csv.DictReader(fh):
            entity_id = rec.get("entity_id")
            if entity_id not in rows:
                continue
            lu = _ts(rec["last_changed"])
            st = State(entity_id, rec["state"], {"unit_of_measurement": units[entity_id]})
            rows[entity_id].append(Row(lu, None, st))
    for v in rows.values():
        v.sort(key=lambda r: r.lu)
    return History(rows, [], from_csv=True)


# --- the replay ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Report:
    ts: float
    role: str
    value: float | None
    startup: bool
    state: State


class Replay:
    """One site with one space, driven exactly like the coordinator drives the core."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        site = dict(cfg.get("site") or {})
        data = dict(cfg["space"])
        entry = SimpleNamespace(data=site, options=site)
        self.params = glue.build_params(entry, data)
        self.state = CoreSpaceState()
        self.site = SiteState()
        self.tg_entered = None if site.get(CONF_GROUND_REFERENCE) is None else float(site[CONF_GROUND_REFERENCE])
        self.rh_offset = float(data.get(CONF_RH_OFFSET, c.RH_OFFSET_PCT.value))
        self.stale_s = glue._effective(data, CONF_STALE_SENSOR_OVERRIDE, site, OPT_STALE_SENSOR, c.STALE_SENSOR_S.value)
        self.stale_out_s = float(site.get(OPT_STALE_OUTDOOR, c.STALE_OUTDOOR_S.value))
        self.frozen_s = glue._effective(data, CONF_FROZEN_OVERRIDE, site, OPT_FROZEN, c.FROZEN_LIMIT_S.value)
        self.site_frozen_s = float(site.get(OPT_FROZEN, c.FROZEN_LIMIT_S.value))
        self.movement_k = glue._effective(
            data, CONF_PROBE_FROZEN_MOVEMENT_OVERRIDE, site, OPT_PROBE_FROZEN_MOVEMENT, c.PROBE_FROZEN_MOVEMENT_K.value
        )
        self.user_f = data.get(CONF_CALIBRATED_F)
        self.sources = {AIR_T: data["air_temperature"], AIR_RH: data["air_humidity"]}
        if data.get(CONF_PROBE):
            self.sources[PROBE] = data[CONF_PROBE]
        if site.get(CONF_OUTDOOR_TEMPERATURE):
            self.sources[OUTDOOR_T] = site[CONF_OUTDOOR_TEMPERATURE]
        self.trackers = {role: fr.InputTracker() for role in self.sources}
        self.last_state: dict[str, State | None] = {role: None for role in self.sources}
        self.air: HourAccumulator | None = None
        self.probe: ScalarAccumulator | None = None
        self.out_t: ScalarAccumulator | None = None
        self.pending: dict[str, dict[int, Any]] = {AIR_T: {}, PROBE: {}, OUTDOOR_T: {}}
        self.results: list[tuple[int, series.HourResult, dict[str, Any]]] = []

    @property
    def outdoor_is_weather(self) -> bool:
        return self.sources.get(OUTDOOR_T, "").startswith("weather.")

    def stale_for(self, role: str) -> float:
        return self.stale_out_s if role == OUTDOOR_T else self.stale_s

    def convert(self, role: str, st: State | None) -> float | None:
        if role == OUTDOOR_T:
            return glue.read_temperature(st, fr.Role.OUTDOOR_T)
        if role == AIR_T:
            return glue.read_temperature(st, fr.Role.AIR_T)
        if role == AIR_RH:
            return glue.read_percentage(st, self.rh_offset)
        return glue.read_temperature(st, fr.Role.PROBE_T)

    def start(self, ts: float) -> None:
        start = hour_start(hour_index(ts))
        self.air = HourAccumulator(hour_start=start, stale_s=self.stale_s)
        if PROBE in self.sources:
            self.probe = ScalarAccumulator(start, self.stale_s)
        if OUTDOOR_T in self.sources:
            self.out_t = ScalarAccumulator(start, self.stale_out_s)
        if self.user_f is not None and self.params.cfg.is_exterior_surface_room:
            self.state.calibrated_f_record = {
                "f": float(self.user_f),
                "date": hour_index(ts) // c.HOURS_PER_DAY.value,
                "n_hours": None,
                "route": "user",
            }

    def _collect(self, role: str, hours: list[Any]) -> None:
        for h in hours:
            self.pending[role][hour_index(h.hour_start)] = h

    def report(self, role: str, ts: float, value: float | None) -> None:
        if role in (AIR_T, AIR_RH):
            self._collect(AIR_T, self.air.report("T" if role == AIR_T else "RH", ts, value))
            until = fr.air_frozen_from(
                self.trackers[AIR_T].last_value_change, self.trackers[AIR_RH].last_value_change, self.frozen_s
            )
            self._collect(AIR_T, self.air.set_until(ts, until))
        elif role == PROBE:
            self._collect(PROBE, self.probe.report(ts, value))
        elif role == OUTDOOR_T:
            self._collect(OUTDOOR_T, self.out_t.report(ts, value))
            if self.outdoor_is_weather:
                until = fr.single_frozen_from(self.trackers[OUTDOOR_T].last_value_change, self.site_frozen_s)
                self._collect(OUTDOOR_T, self.out_t.set_until(ts, until))

    def stop(self, ts: float) -> None:
        self._collect(AIR_T, self.air.stop(ts))
        if self.probe is not None:
            self._collect(PROBE, self.probe.stop(ts))
        if self.out_t is not None:
            self._collect(OUTDOOR_T, self.out_t.stop(ts))

    def _status(self, role: str, now: float, frozen_from: float | None) -> fr.Status:
        valid = self.convert(role, self.last_state[role]) is not None
        return fr.status(now, self.trackers[role], valid, self.stale_for(role), frozen_from)

    def _statuses(self, now: float) -> dict[str, frozenset[str]]:
        st: dict[str, fr.Status] = {}
        air_frozen = fr.air_frozen_from(
            self.trackers[AIR_T].last_value_change, self.trackers[AIR_RH].last_value_change, self.frozen_s
        )
        for role in (AIR_T, AIR_RH):
            st[role] = self._status(role, now, air_frozen)
        if PROBE in self.sources:
            moved = self.state.flag_state.get("probe_moved")
            frozen = fr.single_frozen_from(self.trackers[PROBE].last_value_change, self.frozen_s) if moved else None
            st[PROBE] = self._status(PROBE, now, frozen)
        if OUTDOOR_T in self.sources and self.params.cfg.needs_outdoor:
            frozen = (
                fr.single_frozen_from(self.trackers[OUTDOOR_T].last_value_change, self.site_frozen_s)
                if self.outdoor_is_weather
                else None
            )
            st[OUTDOOR_T] = self._status(OUTDOOR_T, now, frozen)
        return {
            kind: frozenset(k for k, v in st.items() if v is status)
            for kind, status in (
                ("stale", fr.Status.STALE),
                ("frozen", fr.Status.FROZEN),
                ("invalid", fr.Status.INVALID),
            )
        }

    def close_hours(self, now: float) -> None:
        self._collect(AIR_T, self.air.advance(now))
        if self.probe is not None:
            self._collect(PROBE, self.probe.advance(now))
        if self.out_t is not None:
            self._collect(OUTDOOR_T, self.out_t.advance(now))
        hours = sorted(set(self.pending[AIR_T]) | set(self.pending[OUTDOOR_T]))
        if not hours:
            return
        roles = self._statuses(now)
        for h in hours:
            self._close(h, roles)

    def _close(self, h: int, roles: dict[str, frozenset[str]]) -> None:
        out_t = self.pending[OUTDOOR_T].pop(h, None)
        to = out_t.mean if out_t is not None and out_t.valid else None
        air = self.pending[AIR_T].pop(h, None)
        valid = air is not None and air.valid
        sh = series.site_close_hour(self.site, h, to, t_ref([air.t_mean] if valid else []), self.tg_entered)
        probe = self.pending[PROBE].pop(h, None)
        inp = series.HourInputs(
            hour=h,
            air_valid=valid,
            ti=air.t_mean if valid else None,
            e=air.e_mean if valid else None,
            probe_ts=probe.mean if probe is not None and probe.valid else None,
            to=to if sh is not None else None,
            to24=sh.to24 if sh is not None else None,
            tg=sh.tg if sh is not None else series.tg_in_use(self.site, self.tg_entered)[0],
            stale_roles=roles["stale"],
            frozen_roles=roles["frozen"],
            invalid_roles=roles["invalid"],
            near_grade_colder_on=sh.near_grade_colder_on if sh is not None else self.site.near_grade_on,
        )
        res = series.advance_hour(self.state, inp, self.params)
        if res is None:
            return
        rh = None if not valid else air.rh_equiv
        self.results.append((h, res, {"ti": inp.ti, "rh": rh}))
        self._update_probe_frozen(h)

    def _update_probe_frozen(self, h: int) -> None:
        """As the coordinator: a steady probe is frozen only when air T or To moved."""
        window = max(1, math.ceil(self.frozen_s / c.HOUR_S.value))
        air_range = series.window_range([r.get("ti") for r in self.state.ring[-window:]])
        to_range = series.window_range([v for _, v in self.site.to_ring[-window:]])
        moved = any(r is not None and r > self.movement_k for r in (air_range, to_range))
        if self.probe is not None:
            until = fr.single_frozen_from(self.trackers[PROBE].last_value_change, self.frozen_s) if moved else None
            self._collect(PROBE, self.probe.set_until(max(hour_start(h + 1), self.probe.cursor), until))
        self.state.flag_state["probe_moved"] = moved


def build_reports(
    rp: Replay, hist: History
) -> tuple[list[Report], list[tuple[float, float]], list[tuple[float, float]], list[float]]:
    """Reports in time order, ambiguous spans (categories 1 and 3), stale-gap spans (CSV report
    marking only) and HA stop times. Mirrors ``history.build_reports``."""
    stops = [b for _, b in hist.runs if b is not None]
    starts = [a for a, _ in hist.runs]
    reports: list[Report] = []
    spans: list[tuple[float, float]] = []
    gaps: list[tuple[float, float]] = []
    for role, entity_id in rp.sources.items():
        stale = rp.stale_for(role)
        recs = []
        rows = hist.rows.get(entity_id, [])
        for i, row in enumerate(rows):
            weather = entity_id.startswith("weather.")
            rep = row.lu if weather or row.lr is None else max(row.lr, row.lu)
            value = rp.convert(role, row.state)
            recs.append((row.lu, rep if rep > row.lu else None, value))
            stop = max((s for s in stops if s <= row.lu), default=None)
            nxt_start = min((a for a in starts if stop is not None and a > stop), default=None)
            startup = stop is not None and nxt_start is not None and stop <= row.lu < nxt_start
            reports.append(Report(row.lu, role, value, startup, row.state))
            t = row.lu + stale
            while t < rep and not startup:
                reports.append(Report(t, role, value, False, row.state))
                t += stale
            if rep > row.lu and not startup:
                reports.append(Report(rep, role, value, False, row.state))
            nxt = rows[i + 1].lu if i + 1 < len(rows) else None
            if nxt is not None and nxt - row.lu > stale:
                gaps.append((row.lu + stale, nxt))
        spans += backfill_ambiguous_spans(recs, stale)
        for s in stops:
            before = [r for r in recs if r[0] < s]
            if before and before[-1][1] is None:  # last row before a stop, last_reported unknown
                spans.append((before[-1][0], s))
    spans += hist.crash_spans
    reports.sort(key=lambda r: r.ts)
    return reports, spans, gaps, stops


def _hours(spans: list[tuple[float, float]]) -> set[int]:
    return {h for a, b in spans if b > a for h in range(hour_index(a), hour_index(b) + 1)}


def run(cfg: dict[str, Any], hist: History) -> tuple[list[dict[str, Any]], dict[str, int]]:
    rp = Replay(cfg)
    reports, spans, gaps, stops = build_reports(rp, hist)
    if not reports:
        return [], {"hours": 0, "ambiguous": 0, "stale_ambiguous": 0}
    rp.start(reports[0].ts)
    pending_stops = sorted(stops)
    for rep in reports:
        while pending_stops and pending_stops[0] <= rep.ts:
            rp.close_hours(pending_stops[0])
            rp.stop(pending_stops.pop(0))
        rp.close_hours(rep.ts)
        rp.last_state[rep.role] = rep.state
        tracker = rp.trackers[rep.role]
        if rep.startup:
            tracker.on_startup_read(rep.ts, rep.value)
            continue
        tracker.on_report(rep.ts, rep.value)
        rp.report(rep.role, rep.ts, rep.value)
    # The hour holding the last row stays open: the export ends there (no invented data).
    ambiguous = _hours(spans)
    stale_amb = _hours(gaps) if hist.from_csv else set()
    out = []
    for h, res, air in rp.results:
        v = res.verdict
        out.append(
            {
                "hour_utc": datetime.fromtimestamp(hour_start(h), UTC).isoformat(),
                "ambiguous": int(hist.from_csv or h in ambiguous),
                "stale_ambiguous": int(h in stale_amb),
                "air_valid": int(air["ti"] is not None),
                "air_temperature": air["ti"],
                "air_humidity": air["rh"],
                "m_l": res.m_l,
                "m_e": res.m_e,
                "m_c": res.m_c,
                "c_status": res.c_status,
                "mold_index": res.index,
                "index_series": res.index_series,
                "verdict": v.state,
                "qualifier": v.qualifier,
                "band_source": v.band_source,
                "confidence": res.confidence,
                "surface_method": res.surface_method,
                "surface_temperature": res.surface_ts,
                "surface_humidity": res.surface_rhs,
                "flags": ";".join(sorted(res.flags)),
            }
        )
    summary = {
        "hours": len(out),
        "ambiguous": sum(r["ambiguous"] for r in out),
        "stale_ambiguous": sum(r["stale_ambiguous"] for r in out),
    }
    return out, summary


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: "" if r[k] is None else r[k] for k in COLUMNS})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True, type=Path, help="recorder database copy (.db) or history CSV export")
    ap.add_argument("--config", required=True, type=Path, help="site and space config (YAML or JSON)")
    ap.add_argument("--out", required=True, type=Path, help="output CSV, one row per UTC hour")
    args = ap.parse_args(argv)
    if args.out.resolve() == args.input.resolve():
        raise SystemExit("--out must differ from --input (the input is never written)")
    cfg = load_config(args.config)
    entities = [cfg["space"]["air_temperature"], cfg["space"]["air_humidity"]]
    for key, block in ((CONF_PROBE, "space"), (CONF_OUTDOOR_TEMPERATURE, "site")):
        if (cfg.get(block) or {}).get(key):
            entities.append(cfg[block][key])
    if args.input.suffix.lower() == ".csv":
        hist = read_csv(args.input, entities, dict(cfg.get("units") or {}))
    else:
        hist = read_db(args.input, entities)
    rows, summary = run(cfg, hist)
    write_csv(args.out, rows)
    print(
        f"hours: {summary['hours']}; ambiguous (never compared): {summary['ambiguous']}; "
        f"stale-ambiguous (CSV report only): {summary['stale_ambiguous']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
