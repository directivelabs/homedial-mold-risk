"""Diagnostics download (spec HA §7.18).

Diagnostics are often posted publicly, so they must not reveal the house:
- no entity IDs (role keys instead), no site, space, device or area names, no free text;
- no hourly or timestamped measurement series, no absolute outdoor temperature, no T_g;
- ages are durations, not timestamps.
The opt-in detailed export (site option, off by default) adds hourly rows with relative
hours and Ti − To, never absolute Ti, To or Ts.
"""

from __future__ import annotations

from statistics import fmean
from typing import TYPE_CHECKING, Any

from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from .const import DOMAIN, OPT_DETAILED_DIAGNOSTICS
from .core import series
from .core.psychro import e_w, in_magnus_range, surface_rh
from .core.state import MODEL_VERSION

if TYPE_CHECKING:
    from . import HygriskConfigEntry
    from .coordinator import HygriskCoordinator, SpaceRuntime


def _stats(values: list[float]) -> dict[str, float] | None:
    if not values:
        return None
    return {"min": min(values), "max": max(values), "mean": fmean(values)}


def _input_health(coord: HygriskCoordinator, rt: SpaceRuntime, now: float) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for role, tracker in rt.trackers.items():
        state = coord.hass.states.get(rt.sources[role])
        out[role] = {
            "unit_seen": state.attributes.get("unit_of_measurement") if state is not None else None,
            "seconds_since_report": None if tracker.last_report_seen is None else now - tracker.last_report_seen,
            "seconds_since_change": None if tracker.last_value_change is None else now - tracker.last_value_change,
            "status": str(rt.statuses[role]) if role in rt.statuses else None,
        }
    return out


def _space_summary(coord: HygriskCoordinator, rt: SpaceRuntime, now: float, detailed: bool) -> dict[str, Any]:
    p = rt.params
    st = rt.state
    data = rt.subentry.data
    ring = st.ring
    valid = [r for r in ring if r["valid_bits"] and r["ti"] is not None]
    surface = [
        (r["ts_e"], surface_rh(r["e"], r["ts_e"])[0])
        for r in valid
        if r["ts_e"] is not None and r["e"] is not None and in_magnus_range(r["ts_e"])
    ]
    diag = series.ring_diagnostics(st, p.cls)
    live = rt.live
    out: dict[str, Any] = {
        "config": {
            "space_type": p.cfg.space_type,
            "crawl_type": p.crawl_type,
            "attic_type": data.get("attic_type"),
            "exterior_surface": p.cfg.exterior_surface,
            "ground_contact": p.cfg.ground_contact,
            "wall_covering": p.wall_covering,
            "room_above_linked": rt.room_above_id is not None,
            "joist_offset_k": p.joist_offset_k,
            "spot_preset": data.get("spot_preset"),
            "material_class": p.cls.key,
            "k3": p.k3,
            "band_scheme": "shifted" if p.shifted_bands else "interior",
            "tolerance_t_k": p.tol_t_k,
            "tolerance_rh_pct": p.tol_rh_pct,
            "stale_s": rt.stale_s,
            "frozen_s": rt.frozen_s,
            "probe_frozen_movement_k": rt.probe_movement_k,
            "calibration_night_only": p.calibration_night_only,
            "inputs": sorted(rt.sources),
        },
        "engine": {
            "param_hash": st.param_hash,
            "series": {k: {"m": st.get_series(k).m, "tau": st.get_series(k).tau} for k in ("L", "E", "C")},
            "flags": sorted(code.lower() for code in live.flags) if live is not None else None,
            "confidence": (rt.result.confidence if rt.result is not None else st.outputs.get("confidence")),
            "verdict": (st.outputs.get("verdict") or {}).get("state"),
            "surface_method": rt.result.surface_method if rt.result is not None else None,
        },
        "last_30_days": {
            "valid_hours": len(valid),
            "coverage_pct": diag.coverage_pct,
            "ti": _stats([r["ti"] for r in valid]),
            "surface_humidity": _stats([rh for _, rh in surface]),
            "surface_temperature": _stats([ts for ts, _ in surface]),
            "hours_by_method": diag.hours_by_method,
            "approximate_hours": diag.approximate_hours,
        },
        "input_health": _input_health(coord, rt, now),
    }
    if detailed:
        out["hourly"] = _detailed_rows(rt, now)
    return out


def _detailed_rows(rt: SpaceRuntime, now: float) -> list[dict[str, Any]]:
    """Opt-in rows: relative hours, Ti − To, f used, air and surface RH, method, validity.
    No absolute Ti, To or Ts (Ti with Ti − To would reveal To)."""
    current = series.hour_of(now)
    rows = []
    for r in rt.state.ring:
        ti, to, ts, e = r["ti"], r["to"], r["ts_e"], r["e"]
        dt = ti - to if ti is not None and to is not None else None
        f_used = (ts - to) / dt if dt is not None and dt != 0 and ts is not None else None
        rows.append(
            {
                "hours_before_export": current - r["hour"],
                "ti_minus_to": dt,
                "f_used": f_used,
                "air_rh": 100 * e / e_w(ti) if e is not None and ti is not None and in_magnus_range(ti) else None,
                "surface_rh": surface_rh(e, ts)[0]
                if e is not None and ts is not None and in_magnus_range(ts)
                else None,
                "method": r["method_e"],
                "valid": bool(r["valid_bits"]),
            }
        )
    return rows


def _site_summary(hass: HomeAssistant, coord: HygriskCoordinator) -> dict[str, Any]:
    _tg, source = series.tg_in_use(coord.site, coord.tg_entered)
    return {
        "home_assistant": HA_VERSION,
        "model_version": MODEL_VERSION,
        "unit_system": hass.config.units.temperature_unit,
        "store_unreadable": coord.store_unreadable,
        "outdoor_configured": coord.outdoor_entity is not None,
        "outdoor_kind": None
        if coord.outdoor_entity is None
        else ("weather" if coord.outdoor_entity.startswith("weather.") else "sensor"),
        "outdoor_status": None if coord.outdoor_status is None else str(coord.outdoor_status),
        "ground_reference_source": source,
        "ground_reference_days": coord.site.tg_days,
        "regime": None if coord.site_hour is None else str(coord.site_hour.regime),
        "backfill": None
        if coord.backfill_report is None
        else {
            "seconds_replayed": coord.backfill_report.end - coord.backfill_report.start,
            "recorder_rows": coord.backfill_report.rows,
            "ambiguous_hours": coord.backfill_report.ambiguous_hours,
        },
    }


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: HygriskConfigEntry) -> dict[str, Any]:
    coord = entry.runtime_data.coordinator
    now = dt_util.utcnow().timestamp()
    detailed = bool(entry.options.get(OPT_DETAILED_DIAGNOSTICS, False))
    spaces = [_space_summary(coord, rt, now, detailed) for rt in coord.spaces.values()]
    return {"site": _site_summary(hass, coord), "spaces": spaces}


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: HygriskConfigEntry, device: dr.DeviceEntry
) -> dict[str, Any]:
    coord = entry.runtime_data.coordinator
    now = dt_util.utcnow().timestamp()
    detailed = bool(entry.options.get(OPT_DETAILED_DIAGNOSTICS, False))
    ids = {ident for domain, ident in device.identifiers if domain == DOMAIN}
    spaces = [_space_summary(coord, rt, now, detailed) for sid, rt in coord.spaces.items() if sid in ids]
    return {"site": _site_summary(hass, coord), "spaces": spaces}
