"""Recorder backfill and long-term statistics warm-up (spec HA §7.15; canonical §H; Math §M.13).

Backfill
- Missed time is replayed from recorder raw states through the live tracker and accumulator
  code. A sensor row is a report at ``last_reported`` (``last_updated`` when that is NULL); a
  weather row is a report at ``last_updated``. A recorded value is fresh until the next row,
  its report time plus the stale limit, or the next HA stop, whichever is first: the replay
  re-reports a held value every stale limit up to the row's report time, which gives exactly
  that span through the live accumulator. There is no backfill-only hold.
- Rows between the last stop and HA started are treated as startup reads (rule 3): value
  only, never a report. Time the live accumulators already covered is never replayed.
- Ambiguous hours (Math §M.13 categories 1 and 3) are counted and reported, never compared.

Warm-up (opt-in, first setup of a space only)
- Hourly means from long-term statistics (temperature requested in °C after a metadata unit
  check; humidity only in %) for the ring window before first setup. Every warm-up hour is
  approximate (HISTORY_APPROXIMATE); unusable statistics raise WARMUP_SKIPPED.
- Every recorder call is guarded by ``"recorder" in hass.config.components``.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import State
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .core import const as c
from .core import series
from .core.aggregate import backfill_ambiguous_spans, hour_index, hour_start
from .core.psychro import in_magnus_range, vapor_pressure
from .core.surface import trailing_mean

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .coordinator import HygriskCoordinator, Source

_LOGGER = logging.getLogger(__name__)


def recorder_loaded(hass: HomeAssistant) -> bool:
    return "recorder" in hass.config.components


@dataclass(frozen=True)
class Report:
    ts: float
    src: Source
    value: float | None
    startup: bool  # rule 3: value comparison only


@dataclass(frozen=True)
class BackfillReport:
    start: float
    end: float
    rows: int
    ambiguous_hours: int


async def _fetch_rows(hass: HomeAssistant, entity_id: str, start: float, end: float) -> list[State]:
    from homeassistant.components.recorder import get_instance, history  # imported only when the recorder is loaded

    start_dt, end_dt = dt_util.utc_from_timestamp(start), dt_util.utc_from_timestamp(end)
    rec = get_instance(hass)
    if entity_id.startswith("weather."):
        # A weather temperature change is attribute-only: state_changes_during_period drops it.
        res = await rec.async_add_executor_job(
            lambda: history.get_significant_states(hass, start_dt, end_dt, [entity_id], significant_changes_only=False)
        )
    else:
        res = await rec.async_add_executor_job(
            lambda: history.state_changes_during_period(hass, start_dt, end_dt, entity_id)
        )
    return [s for s in res.get(entity_id, []) if isinstance(s, State)]


def _report_time(state: State) -> float:
    """Sensor rows: last_reported (NULL means equal to last_updated). Weather: last_updated."""
    if state.entity_id.startswith("weather."):  # recorder LazyState has no usable domain
        return state.last_updated_timestamp
    return max(state.last_reported_timestamp, state.last_updated_timestamp)


def _stale_for(coord: HygriskCoordinator, src: Source) -> float:
    if src.space_id is None:
        return coord.stale_outdoor_s
    return coord.spaces[src.space_id].stale_s


def build_reports(
    coord: HygriskCoordinator, rows: dict[str, list[State]], stop: float | None, started_at: float
) -> tuple[list[Report], list[tuple[float, float]]]:
    """Reports in time order, plus ambiguous spans (categories 1 and 3)."""
    reports: list[Report] = []
    spans: list[tuple[float, float]] = []
    for entity_id, states in rows.items():
        for src in coord._by_entity.get(entity_id, ()):
            stale = _stale_for(coord, src)
            recs: list[tuple[float, float | None, Any]] = []
            for st in states:
                lu, rep = st.last_updated_timestamp, _report_time(st)
                value = coord._convert(src, st)
                recs.append((lu, rep if rep > lu else None, value))
                startup = stop is not None and stop <= lu < started_at
                reports.append(Report(lu, src, value, startup))
                t = lu + stale
                while t < rep and not startup:
                    reports.append(Report(t, src, value, False))
                    t += stale
                if rep > lu and not startup:
                    reports.append(Report(rep, src, value, False))
            spans += backfill_ambiguous_spans(recs, stale)
            if stop is not None:
                before = [r for r in recs if r[0] < stop]
                if before and before[-1][1] is None:  # last row before a stop, last_reported unknown
                    spans.append((before[-1][0], stop))
    reports.sort(key=lambda r: r.ts)
    return reports, spans


def _acc_cursor(coord: HygriskCoordinator, src: Source) -> float | None:
    """Time the live accumulator for this role has already covered."""
    if src.space_id is None:
        acc = coord.out_t if src.role == "outdoor_t" else coord.out_pair
        return None if acc is None else acc.cursor
    rt = coord.spaces[src.space_id]
    if src.role in ("air_t", "air_rh"):
        return None if rt.air is None else rt.air.cursor
    acc = rt.extras.get(src.role)
    return None if acc is None else acc.cursor


async def async_backfill(coord: HygriskCoordinator, end: float) -> BackfillReport | None:
    """Replay recorder rows from the earliest accumulator cursor to ``end``."""
    hass = coord.hass
    if not recorder_loaded(hass):
        _LOGGER.info("Recorder not loaded: missed hours stay paused (Hygrisk %s)", coord.entry.title)
        return None
    sources = [src for v in coord._by_entity.values() for src in v]
    cursors = [cur for src in sources if (cur := _acc_cursor(coord, src)) is not None]
    if not cursors:
        return None
    start = min(cursors)
    if start >= end:
        return None
    # Query from one stale limit earlier: the recorder leaves out a row stamped exactly at the
    # query start, and rows before a cursor are skipped below anyway.
    lead = max([coord.stale_outdoor_s, *(rt.stale_s for rt in coord.spaces.values())])
    rows: dict[str, list[State]] = {}
    for entity_id, sources in coord._by_entity.items():
        if all(s.role == "equipment" for s in sources):
            continue
        rows[entity_id] = await _fetch_rows(hass, entity_id, start - lead, end)
    started_at = coord.started_at(end)
    reports, spans = build_reports(coord, rows, coord.restart_stop, started_at)
    stopped = coord.restart_stop is None
    for rep in reports:
        if not stopped and rep.ts >= coord.restart_stop:
            coord._stop_all(coord.restart_stop)
            stopped = True
        tracker = coord._tracker(rep.src)
        if tracker is None:
            continue
        if rep.startup:
            tracker.on_startup_read(rep.ts, rep.value)
            continue
        cursor = _acc_cursor(coord, rep.src)
        if cursor is not None and rep.ts < cursor:
            continue  # already covered live; a hold never crosses a stop
        tracker.on_report(rep.ts, rep.value)
        coord._report(rep.src, rep.ts, rep.value)
        coord._update_frozen(rep.src, rep.ts)
    ambiguous = {
        h for a, b in spans if b > start for h in range(hour_index(max(a, start)), hour_index(min(b, end)) + 1)
    }
    for rt in coord.spaces.values():
        rt.state.flag_state["ambiguous_hours"] = rt.state.flag_state.get("ambiguous_hours", 0) + len(ambiguous)
    return BackfillReport(start, end, sum(len(v) for v in rows.values()), len(ambiguous))


# --- Long-term statistics warm-up ----------------------------------------------------------------


def _stats_unit(meta: dict[str, Any] | None) -> str | None:
    """The statistics unit (``get_metadata`` names it ``unit_of_measurement``)."""
    if meta is None:
        return None
    return meta.get("statistics_unit_of_measurement", meta.get("unit_of_measurement"))


def _temperature_unit_ok(meta: dict[str, Any] | None) -> bool:
    return _stats_unit(meta) in TemperatureConverter.VALID_UNITS


def _humidity_unit_ok(meta: dict[str, Any] | None) -> bool:
    return _stats_unit(meta) == PERCENTAGE


async def _statistics(
    hass: HomeAssistant, ids: set[str], start: float, end: float
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[int, float]]]:
    from homeassistant.components.recorder import get_instance, statistics  # imported only when the recorder is loaded

    rec = get_instance(hass)
    meta = await rec.async_add_executor_job(lambda: statistics.get_metadata(hass, statistic_ids=ids))
    stats = await rec.async_add_executor_job(
        lambda: statistics.statistics_during_period(
            hass,
            dt_util.utc_from_timestamp(start),
            dt_util.utc_from_timestamp(end),
            ids,
            "hour",
            {"temperature": UnitOfTemperature.CELSIUS},
            {"mean"},
        )
    )
    means: dict[str, dict[int, float]] = {}
    for sid, rows in stats.items():
        means[sid] = {}
        for row in rows:
            start_ts = row["start"]
            if not isinstance(start_ts, (int, float)):
                start_ts = start_ts.timestamp()
            mean = row.get("mean")
            if mean is not None and math.isfinite(mean):
                means[sid][hour_index(start_ts)] = float(mean)
    return {sid: dict(m[1]) for sid, m in meta.items()}, means


async def async_warmup(coord: HygriskCoordinator, sids: list[str], now: float) -> None:
    """Warm up brand-new spaces from hourly statistics before live processing starts."""
    hass = coord.hass
    if not sids or not recorder_loaded(hass):
        return
    first_live = hour_index(now)
    start_h = first_live - c.RING_HOURS.value
    ids: set[str] = set()
    for sid in sids:
        ids |= {e for r, e in coord.spaces[sid].sources.items() if r in ("air_t", "air_rh", "probe")}
    if coord.outdoor_entity is not None and not coord.outdoor_entity.startswith("weather."):
        ids.add(coord.outdoor_entity)
    meta, means = await _statistics(hass, ids, hour_start(start_h), hour_start(first_live))
    out_ent = coord.outdoor_entity
    outdoor = means.get(out_ent, {}) if out_ent is not None and _temperature_unit_ok(meta.get(out_ent)) else {}
    tg = series.tg_in_use(coord.site, coord.tg_entered)[0]
    for sid in sids:
        rt = coord.spaces[sid]
        t_id, rh_id, p_id = rt.sources["air_t"], rt.sources["air_rh"], rt.sources.get("probe")
        if not (_temperature_unit_ok(meta.get(t_id)) and _humidity_unit_ok(meta.get(rh_id))):
            rt.state.flag_state["warmup_skipped"] = True
            continue
        t_means, rh_means = means.get(t_id, {}), means.get(rh_id, {})
        probe = means.get(p_id, {}) if p_id is not None and _temperature_unit_ok(meta.get(p_id)) else {}
        hours = sorted(set(t_means) & set(rh_means))
        if not hours:
            rt.state.flag_state["warmup_skipped"] = True
            continue
        last = None
        for h in hours:
            lo, hi = c.RH_PLAUSIBLE_PCT.value
            ti, rh = t_means[h], min(max(rh_means[h] + rt.rh_offset, lo), hi)
            to24 = trailing_mean([outdoor.get(k) for k in range(h - c.TO24_WINDOW_H.value + 1, h + 1)])
            last = series.advance_hour(
                rt.state,
                series.HourInputs(
                    hour=h,
                    air_valid=True,
                    ti=ti,
                    e=vapor_pressure(ti, rh) if in_magnus_range(ti) else None,
                    probe_ts=probe.get(h),
                    to=outdoor.get(h),
                    to24=to24,
                    tg=tg,
                    approximate=True,
                ),
                rt.params,
            )
        if last is not None:
            rt.state.outputs = series.seed_outputs(last)  # index-type outputs only (canonical §H)
