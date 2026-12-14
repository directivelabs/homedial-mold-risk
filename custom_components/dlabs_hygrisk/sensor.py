"""Sensors (spec HA §7.11.1-§7.11.3).

Index-type sensors are seeded from the Store at startup (canonical §H); instantaneous ones
stay unavailable until the first hour closes in this session. Nothing shows 0 for missing
data: missing is None (unknown) or unavailable.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import HygriskConfigEntry
from .coordinator import (
    OUTDOOR_T,
    WOOD_MC,
    HygriskCoordinator,
    SpaceRuntime,
    read_percentage,
)
from .core import advice as _advice
from .core import const as c
from .core import diagnostics as _diag
from .core import series
from .core.state import MODEL_VERSION
from .core.surface import Regime
from .entity import HygriskEntity, HygriskEntityDescription

VERDICT_STATES = ["low", "watch", "elevated", "high", "uncertain"]
CONFIDENCE_STATES = ["high", "medium", "low", "none"]
SURFACE_METHODS = ["measured", "calibrated", "design", "room_air", "bounded"]
ADVICE_KEYS = list(_advice.CATALOG)
REGIMES = [str(r) for r in Regime]
OUTDOOR_STATUSES = ["ok", "stale", "frozen", "invalid", "not_configured"]
MODEL_UNCERTAINTY = "authors_lab_estimate"


def _c_capable(_coord: HygriskCoordinator, rt: SpaceRuntime) -> bool:
    return rt.cfg.cold_bound_kind is not None


def _always(_coord: HygriskCoordinator, _rt: SpaceRuntime) -> bool:
    return True


@dataclass(frozen=True, kw_only=True)
class HygriskSensorDescription(HygriskEntityDescription, SensorEntityDescription):
    """``value`` returns (available, state); ``attrs`` the extra attributes."""

    value: Callable[[HygriskSensor], tuple[bool, Any]]
    attrs: Callable[[HygriskSensor], dict[str, Any]] | None = None
    delta: bool = False  # a temperature difference: native °C, TEMPERATURE_DELTA (HA §7.12; O-14)


# --- shared availability rules ------------------------------------------------------------------


def _blocked(s: HygriskSensor) -> bool:
    """Risk and index entities: unavailable with an unreadable Store or invalid air now."""
    rt = s.rt
    return s.coordinator.store_unreadable is not None or (rt.live is not None and not rt.live.air_ok)


def _instant_ok(s: HygriskSensor) -> bool:
    """Instantaneous outputs: only after an hour closed in this session, and air valid now."""
    return not _blocked(s) and s.rt.result is not None


def _seeded(s: HygriskSensor, key: str) -> Any:
    """This session's value if an hour closed, else the Store-seeded value."""
    r = s.rt.result
    if r is not None:
        return {
            "index": r.index,
            "index_series": r.index_series,
            "index_room_air": r.index_room_air,
            "index_cautious": r.index_cautious,
            "confidence": r.confidence,
            "partial": r.partial,
            "collapsed": r.collapsed,
            "cold_bound_source": str(r.cold_bound.source) if r.cold_bound and r.cold_bound.source else None,
            "verdict": {
                "state": r.verdict.state,
                "qualifier": r.verdict.qualifier,
                "band_source": r.verdict.band_source,
                "reason": str(r.verdict.reason),
            },
        }[key]
    return s.rt.state.outputs.get(key)


def _verdict(s: HygriskSensor) -> dict[str, Any]:
    return _seeded(s, "verdict") or {}


def _risk_value(s: HygriskSensor) -> tuple[bool, Any]:
    state = _verdict(s).get("state")
    if _blocked(s) or state in (None, "unavailable"):
        return False, None
    return True, state


def _risk_attrs(s: HygriskSensor) -> dict[str, Any]:
    v = _verdict(s)
    flags = s.rt.live.flags if s.rt.live is not None else frozenset(s.rt.state.outputs.get("flags") or ())
    return {
        "qualifier": v.get("qualifier"),
        "band_source": v.get("band_source"),
        "reason": v.get("reason"),
        "reason_codes": sorted(code.lower() for code in flags),
    }


def _index_value(key: str) -> Callable[[HygriskSensor], tuple[bool, Any]]:
    def value(s: HygriskSensor) -> tuple[bool, Any]:
        m = _seeded(s, key)
        if _blocked(s) or m is None:
            return False, None
        return True, m

    return value


def _index_attrs(s: HygriskSensor) -> dict[str, Any]:
    rt = s.rt
    st = rt.state
    diag = series.ring_diagnostics(st, rt.params.cls)
    first = st.first_hour
    return {
        "series": _seeded(s, "index_series"),
        "model_uncertainty": MODEL_UNCERTAINTY,
        "material_class": rt.params.cls.key,
        "decline_coefficient": rt.params.k3,
        "hours_by_method": {k: diag.hours_by_method.get(k, 0) for k in series.E_METHODS},
        "approximate_hours": diag.approximate_hours,
        "history_start": None if first is None else dt_util.utc_from_timestamp(first * c.HOUR_S.value).isoformat(),
    }


def _cautious_value(s: HygriskSensor) -> tuple[bool, Any]:
    r = s.rt.result
    if r is not None and r.c_status in ("paused", "unavailable"):
        return False, None
    return _index_value("index_cautious")(s)


def _cautious_attrs(s: HygriskSensor) -> dict[str, Any]:
    return {
        "cold_bound_source": _seeded(s, "cold_bound_source"),
        "partial": _seeded(s, "partial"),
        "collapsed": _seeded(s, "collapsed"),
    }


def _confidence(s: HygriskSensor) -> tuple[bool, Any]:
    available, _ = _risk_value(s)
    if not available:
        return True, "none"  # never unavailable; none only when the risk entities are
    return True, _seeded(s, "confidence") or "none"


def _critical(s: HygriskSensor) -> tuple[bool, Any]:
    r = s.rt.result
    if not _instant_ok(s) or r.critical_ts is None:
        return False, None
    return True, r.critical_ts.value


def _critical_attrs(s: HygriskSensor) -> dict[str, Any]:
    r = s.rt.result
    if r is None or r.critical_ts is None:
        return {}
    band = r.critical_band
    attrs = s.absolute_attrs({"low": band.low if band else None, "high": band.high if band else None})
    attrs["reason"] = str(r.critical_ts.reason) if r.critical_ts.reason is not None else None
    return attrs


def _surface_ts(s: HygriskSensor) -> tuple[bool, Any]:
    r = s.rt.result
    if not _instant_ok(s) or r.surface_ts is None:
        return False, None
    return True, r.surface_ts


def _surface_rhs(s: HygriskSensor) -> tuple[bool, Any]:
    ok, _ = _surface_ts(s)
    if not ok:
        return False, None
    return True, s.rt.result.surface_rhs  # None (unknown) when Ts is outside the Magnus range


def _surface_attrs(s: HygriskSensor) -> dict[str, Any]:
    r = s.rt.result
    if r is None:
        return {}
    return {"method": r.surface_method, "partial": r.partial if r.surface_method == "bounded" else False}


def _surface_rhs_attrs(s: HygriskSensor) -> dict[str, Any]:
    r = s.rt.result
    if r is None:
        return {}
    band = r.surface_rh_band
    return {"low": band.low if band else None, "high": band.high if band else None, **_surface_attrs(s)}


def _dew_point(s: HygriskSensor) -> tuple[bool, Any]:
    if not _instant_ok(s) or s.rt.result.facts.ti is None:
        return False, None
    return True, s.rt.result.dew_point  # unknown in out_of_range_air hours


def _dew_point_attrs(s: HygriskSensor) -> dict[str, Any]:
    r = s.rt.result
    if r is None:
        return {}
    band = r.dew_point_band
    return s.absolute_attrs({"low": band.low if band else None, "high": band.high if band else None})


def _margin(s: HygriskSensor) -> tuple[bool, Any]:
    ok, _ = _surface_ts(s)
    if not ok:
        return False, None
    return True, s.rt.result.dew_point_margin_k


def _advice_value(s: HygriskSensor) -> tuple[bool, Any]:
    keys = _advice_keys(s)
    return True, keys[0] if keys else None


def _advice_keys(s: HygriskSensor) -> list[str]:
    live = s.rt.live
    keys = list(live.advice) if live is not None else []
    return [k for k in keys if k != _advice.FOOTER]


def _advice_attrs(s: HygriskSensor) -> dict[str, Any]:
    keys = _advice_keys(s)
    return {
        "advice_2": next(iter(keys[1:2]), None),
        "advice_3": next(iter(keys[2:3]), None),
        "footer": _advice.FOOTER,
        "evidence_grade": _advice.evidence_grade(keys[0]) if keys else None,
    }


def _surface_method(s: HygriskSensor) -> tuple[bool, Any]:
    r = s.rt.result
    if not _instant_ok(s) or r.surface_method is None:
        return False, None
    return True, r.surface_method


def _ring_value(field: str) -> Callable[[HygriskSensor], tuple[bool, Any]]:
    def value(s: HygriskSensor) -> tuple[bool, Any]:
        if s.coordinator.store_unreadable is not None:
            return False, None
        diag = series.ring_diagnostics(s.rt.state, s.rt.params.cls)
        v = getattr(diag, field)
        return v is not None, v

    return value


def _mean_rhs(s: HygriskSensor) -> tuple[bool, Any]:
    if s.coordinator.store_unreadable is not None:
        return False, None
    m = series.ring_diagnostics(s.rt.state, s.rt.params.cls).mean_surface_rh
    return (m is not None), (m.mean_rhs if m is not None else None)


def _mean_rhs_attrs(s: HygriskSensor) -> dict[str, Any]:
    m = series.ring_diagnostics(s.rt.state, s.rt.params.cls).mean_surface_rh
    if m is None:
        return {}
    return {"applies": m.applies, **s.absolute_attrs({"mean_surface_temperature": m.mean_ts})}


def _oldest_report(s: HygriskSensor) -> tuple[bool, Any]:
    seen = [t.last_report_seen for t in s.rt.trackers.values() if t.last_report_seen is not None]
    if not seen:
        return False, None
    return True, dt_util.utc_from_timestamp(min(seen))


def _wood_emc(s: HygriskSensor) -> tuple[bool, Any]:
    """A probe at the probe's temperature, otherwise air; never the C series (Math §M.12)."""
    r = s.rt.result
    if not _instant_ok(s):
        return False, None
    if r.surface_method == "measured":
        v = _diag.wood_emc_checked(r.surface_ts, r.surface_rhs)
    else:
        v = _diag.wood_emc_checked(r.facts.ti, r.rh_air)
    return v is not None, v


def _wood_mc(s: HygriskSensor) -> tuple[bool, Any]:
    v = read_percentage(s.hass.states.get(s.rt.sources[WOOD_MC]))
    return v is not None, v


def _dew_point_rise(s: HygriskSensor) -> tuple[bool, Any]:
    v = s.rt.dew_point_rise_k
    return v is not None and not _blocked(s), v


def _calibrated_factor(s: HygriskSensor) -> tuple[bool, Any]:
    f = s.rt.state.calibrated_f_record.get("f")
    if s.coordinator.store_unreadable is not None or f is None:
        return False, None
    return True, f


def _calibrated_attrs(s: HygriskSensor) -> dict[str, Any]:
    rec = s.rt.state.calibrated_f_record
    f = rec.get("f")
    day = rec.get("date")
    return {
        "ha_calibration_factor": None if f is None else 1 / f,
        "qualifying_hours": rec.get("n_hours"),
        "qualifying_days": rec.get("n_days"),  # absent for a user-entered f
        "last_calibrated": None
        if day is None
        else dt_util.utc_from_timestamp(day * c.HOURS_PER_DAY.value * c.HOUR_S.value).date().isoformat(),
        "route": rec.get("route"),
        "night_only": s.rt.params.calibration_night_only,
    }


def _model_version(s: HygriskSensor) -> tuple[bool, Any]:
    return True, MODEL_VERSION


# --- site sensors ---------------------------------------------------------------------------


def _ground_reference(s: HygriskSensor) -> tuple[bool, Any]:
    coord = s.coordinator
    tg, _source = series.tg_in_use(coord.site, coord.tg_entered)
    return True, tg  # always available; unknown while source = none


def _ground_attrs(s: HygriskSensor) -> dict[str, Any]:
    coord = s.coordinator
    _tg, source = series.tg_in_use(coord.site, coord.tg_entered)
    return {
        "source": source,
        "days_of_data": coord.site.tg_days,
        "valid_days_in_window": coord.site.valid_days_in_window,
    }


def _regime(s: HygriskSensor) -> tuple[bool, Any]:
    sh = s.coordinator.site_hour
    return True, str(sh.regime) if sh is not None else str(Regime.UNKNOWN)


def _outdoor_status(s: HygriskSensor) -> tuple[bool, Any]:
    coord = s.coordinator
    if coord.outdoor_entity is None:
        return True, "not_configured"
    status = coord.outdoor_status
    return True, "invalid" if status is None else str(status)


def _outdoor_attrs(s: HygriskSensor) -> dict[str, Any]:
    coord = s.coordinator
    ent = coord.outdoor_entity
    if ent is None:
        return {}
    state = s.hass.states.get(ent)
    unit = None
    if state is not None:
        unit = state.attributes.get("temperature_unit" if state.domain == "weather" else "unit_of_measurement")
    tracker = coord.site_trackers.get(OUTDOOR_T)
    seen = tracker.last_report_seen if tracker is not None else None
    return {
        "source_kind": "weather" if ent.startswith("weather.") else "sensor",
        "unit": unit,
        "last_report_seen": None if seen is None else dt_util.utc_from_timestamp(seen).isoformat(),
    }


_INDEX = {"state_class": SensorStateClass.MEASUREMENT, "suggested_display_precision": c.DISPLAY_PRECISION_INDEX.value}
_TEMP = {
    "device_class": SensorDeviceClass.TEMPERATURE,
    "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
    "state_class": SensorStateClass.MEASUREMENT,
}
_DIAG = EntityCategory.DIAGNOSTIC

SPACE_SENSORS: tuple[HygriskSensorDescription, ...] = (
    HygriskSensorDescription(
        key="mold_risk",
        device_class=SensorDeviceClass.ENUM,
        options=VERDICT_STATES,
        applies=_always,
        value=_risk_value,
        attrs=_risk_attrs,
    ),
    HygriskSensorDescription(
        key="mold_index", applies=_always, value=_index_value("index"), attrs=_index_attrs, **_INDEX
    ),
    HygriskSensorDescription(key="index_room_air", applies=_always, value=_index_value("index_room_air"), **_INDEX),
    HygriskSensorDescription(
        key="index_cautious", applies=_c_capable, value=_cautious_value, attrs=_cautious_attrs, **_INDEX
    ),
    HygriskSensorDescription(
        key="critical_surface_temperature", applies=_always, value=_critical, attrs=_critical_attrs, **_TEMP
    ),
    HygriskSensorDescription(
        key="surface_humidity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        applies=_always,
        value=_surface_rhs,
        attrs=_surface_rhs_attrs,
    ),
    HygriskSensorDescription(
        key="surface_temperature", applies=_always, value=_surface_ts, attrs=_surface_attrs, **_TEMP
    ),
    HygriskSensorDescription(key="dew_point", applies=_always, value=_dew_point, attrs=_dew_point_attrs, **_TEMP),
    HygriskSensorDescription(
        key="dew_point_margin",
        device_class=SensorDeviceClass.TEMPERATURE_DELTA,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        applies=_always,
        value=_margin,
        attrs=_surface_attrs,
        delta=True,
    ),
    HygriskSensorDescription(
        key="confidence",
        device_class=SensorDeviceClass.ENUM,
        options=CONFIDENCE_STATES,
        applies=_always,
        value=_confidence,
    ),
    HygriskSensorDescription(
        key="advice",
        device_class=SensorDeviceClass.ENUM,
        options=ADVICE_KEYS,
        applies=_always,
        value=_advice_value,
        attrs=_advice_attrs,
    ),
    # Diagnostics (HA §7.11.2)
    HygriskSensorDescription(
        key="surface_method",
        device_class=SensorDeviceClass.ENUM,
        options=SURFACE_METHODS,
        entity_category=_DIAG,
        applies=_always,
        value=_surface_method,
    ),
    HygriskSensorDescription(
        key="hours_above_critical_cautious",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        applies=_c_capable,
        value=_ring_value("hours_above_critical_cautious"),
    ),
    HygriskSensorDescription(
        key="hours_above_critical_estimate",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        applies=_always,
        value=_ring_value("hours_above_critical_estimate"),
    ),
    HygriskSensorDescription(
        key="mean_surface_humidity_30d",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        entity_registry_enabled_default=False,
        applies=_always,
        value=_mean_rhs,
        attrs=_mean_rhs_attrs,
    ),
    HygriskSensorDescription(
        key="data_coverage",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        applies=_always,
        value=_ring_value("coverage_pct"),
    ),
    HygriskSensorDescription(
        key="oldest_input_reported",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=_DIAG,
        entity_registry_enabled_default=False,
        applies=_always,
        value=_oldest_report,
    ),
    HygriskSensorDescription(
        key="wood_emc",
        device_class=SensorDeviceClass.MOISTURE,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        entity_registry_enabled_default=False,
        applies=lambda _c, rt: rt.cfg.space_type in ("crawl_space", "attic"),
        value=_wood_emc,
    ),
    HygriskSensorDescription(
        key="wood_mc_measured",
        device_class=SensorDeviceClass.MOISTURE,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        applies=lambda _c, rt: WOOD_MC in rt.sources,
        value=_wood_mc,
    ),
    HygriskSensorDescription(
        key="dew_point_rise",
        device_class=SensorDeviceClass.TEMPERATURE_DELTA,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=_DIAG,
        applies=lambda _c, rt: rt.cfg.space_type == "bathroom" and rt.reference_space_id is not None,
        value=_dew_point_rise,
        delta=True,
    ),
    HygriskSensorDescription(
        key="calibrated_factor",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=c.DISPLAY_PRECISION_INDEX.value,
        entity_category=_DIAG,
        applies=lambda _c, rt: rt.cfg.is_exterior_surface_room,
        value=_calibrated_factor,
        attrs=_calibrated_attrs,
    ),
    HygriskSensorDescription(
        key="model_version",
        entity_category=_DIAG,
        entity_registry_enabled_default=False,
        applies=_always,
        value=_model_version,
        attrs=lambda s: {"parameter_hash": s.rt.state.param_hash},
    ),
)

SITE_SENSORS: tuple[HygriskSensorDescription, ...] = (
    HygriskSensorDescription(
        key="ground_reference", entity_category=_DIAG, value=_ground_reference, attrs=_ground_attrs, **_TEMP
    ),
    HygriskSensorDescription(key="thermal_regime", device_class=SensorDeviceClass.ENUM, options=REGIMES, value=_regime),
    HygriskSensorDescription(
        key="outdoor_status",
        device_class=SensorDeviceClass.ENUM,
        options=OUTDOOR_STATUSES,
        entity_category=_DIAG,
        value=_outdoor_status,
        attrs=_outdoor_attrs,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HygriskConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    data = entry.runtime_data
    coord = data.coordinator
    async_add_entities([HygriskSensor(coord, None, d, data.version) for d in SITE_SENSORS])
    for rt in coord.spaces.values():
        async_add_entities(
            [HygriskSensor(coord, rt, d, data.version) for d in SPACE_SENSORS if d.applies(coord, rt)],
            config_subentry_id=rt.subentry_id,
        )


class HygriskSensor(HygriskEntity, SensorEntity):
    entity_description: HygriskSensorDescription

    def __init__(
        self,
        coordinator: HygriskCoordinator,
        rt: SpaceRuntime | None,
        description: HygriskSensorDescription,
        version: str | None,
    ) -> None:
        super().__init__(coordinator, rt, description, version)
        if description.key == "index_cautious" and rt is not None and rt.cfg.space_type == "attic":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC  # D-05: attic C is a diagnostic

    @property
    def suggested_unit_of_measurement(self) -> str | None:
        """Differences: the unit system's unit, applied by HA at first registration only; the
        native unit stays °C, so a later unit-system change is no statistics unit change."""
        if self.entity_description.delta:
            return self.system_temperature_unit
        return super().suggested_unit_of_measurement

    @property
    def available(self) -> bool:
        return self.entity_description.value(self)[0]

    @property
    def native_value(self) -> Any:
        available, value = self.entity_description.value(self)
        return value if available else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs
        if fn is None or not self.available:
            return None
        return fn(self)
