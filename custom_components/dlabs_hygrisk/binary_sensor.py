"""Binary sensors (spec HA §7.11.0-§7.11.2).

``data_problem`` and ``result_limited`` are never unavailable, so users can alert on them.
``data_problem`` is never on for OUT_OF_RANGE or SENSOR_RANGE.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HygriskConfigEntry
from .coordinator import DUCT_PROBE, HygriskCoordinator, SpaceRuntime
from .core import flags as _flags
from .entity import HygriskEntity, HygriskEntityDescription


@dataclass(frozen=True, kw_only=True)
class HygriskBinaryDescription(HygriskEntityDescription, BinarySensorEntityDescription):
    """``value`` returns (available, is_on)."""

    value: Callable[[HygriskBinarySensor], tuple[bool, bool | None]]
    attrs: Callable[[HygriskBinarySensor], dict[str, Any]] | None = None


def _blocked(b: HygriskBinarySensor) -> bool:
    rt = b.rt
    return b.coordinator.store_unreadable is not None or (rt.live is not None and not rt.live.air_ok)


def _instant(b: HygriskBinarySensor) -> bool:
    return not _blocked(b) and b.rt.result is not None


def _condensation(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    cond = b.rt.result.condensation if _instant(b) else None
    return (cond is not None), (cond.on if cond is not None else None)


def _condensation_attrs(b: HygriskBinarySensor) -> dict[str, Any]:
    cond = b.rt.result.condensation
    return {"kind": cond.kind if cond is not None else None}


def _condensation_possible(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    cond = b.rt.result.condensation_possible if _instant(b) else None
    return (cond is not None), (cond.on if cond is not None else None)


def _condensation_possible_attrs(b: HygriskBinarySensor) -> dict[str, Any]:
    r = b.rt.result
    cond = r.condensation_possible
    return {"kind": cond.kind if cond is not None else None, "partial": r.partial}


def _seeded(b: HygriskBinarySensor, key: str) -> Any:
    r = b.rt.result
    if r is not None:
        return getattr(r, key)
    return b.rt.state.outputs.get(key)


def _risk_elevated(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    v = _seeded(b, "risk_elevated")
    if _blocked(b) or v is None:
        return False, None
    return True, v


def _risk_possible(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    r = b.rt.result
    if r is not None and r.c_status in ("paused", "unavailable"):
        return False, None
    v = _seeded(b, "risk_possible")
    if b.coordinator.store_unreadable is not None or v is None or _blocked(b):
        return False, None
    return True, v


def _risk_possible_attrs(b: HygriskBinarySensor) -> dict[str, Any]:
    return {"partial": _seeded(b, "partial")}


def _data_problem(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    live = b.rt.live
    return True, bool(live is not None and live.data_problem.on)


def _data_problem_attrs(b: HygriskBinarySensor) -> dict[str, Any]:
    live = b.rt.live
    if live is None:
        return {"inputs": [], "codes": []}
    return {"inputs": list(live.data_problem.inputs), "codes": list(live.data_problem.codes)}


def _result_limited(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    live = b.rt.live
    return True, bool(live is not None and live.result_limited.on)


def _result_limited_attrs(b: HygriskBinarySensor) -> dict[str, Any]:
    live = b.rt.live
    if live is None:
        return {"flags": [], "limiting_flags": []}
    attrs: dict[str, Any] = {
        "flags": list(live.result_limited.flags),
        "limiting_flags": list(live.result_limited.limiting_flags),
    }
    r = b.rt.result
    if "SENSOR_RANGE" in live.flags and r is not None:
        attrs["sensor_range_reason"] = _flags.sensor_range_reason(r.facts)
    if "EQUIPMENT_HEAT" in live.flags:
        driven = r.equipment_driven if r is not None else bool(b.rt.state.outputs.get("equipment_driven"))
        attrs["equipment_source"] = "entity" if driven else "checkbox"
    return attrs


def _result_attr(key: str) -> Callable[[HygriskBinarySensor], tuple[bool, bool | None]]:
    def value(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
        if not _instant(b):
            return False, None
        return True, getattr(b.rt.result, key)  # None: unknown this hour

    return value


def _vent_attrs(b: HygriskBinarySensor) -> dict[str, Any]:
    r = b.rt.result
    return b.absolute_attrs({"outdoor_dew_point": r.outdoor_td}, unit=b.system_temperature_unit)


def _duct(b: HygriskBinarySensor) -> tuple[bool, bool | None]:
    v = b.rt.duct_condensation if _instant(b) else None
    return (v is not None), v


def _c_capable(_c: HygriskCoordinator, rt: SpaceRuntime) -> bool:
    return rt.cfg.cold_bound_kind is not None


def _always(_c: HygriskCoordinator, _rt: SpaceRuntime) -> bool:
    return True


_DIAG = EntityCategory.DIAGNOSTIC

SPACE_BINARY: tuple[HygriskBinaryDescription, ...] = (
    HygriskBinaryDescription(
        key="condensation",
        device_class=BinarySensorDeviceClass.MOISTURE,
        applies=_always,
        value=_condensation,
        attrs=_condensation_attrs,
    ),
    HygriskBinaryDescription(
        key="risk_elevated", device_class=BinarySensorDeviceClass.PROBLEM, applies=_always, value=_risk_elevated
    ),
    HygriskBinaryDescription(
        key="risk_possible",
        device_class=BinarySensorDeviceClass.PROBLEM,
        applies=_c_capable,
        value=_risk_possible,
        attrs=_risk_possible_attrs,
    ),
    HygriskBinaryDescription(
        key="data_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        applies=_always,
        value=_data_problem,
        attrs=_data_problem_attrs,
    ),
    HygriskBinaryDescription(
        key="result_limited",
        device_class=BinarySensorDeviceClass.PROBLEM,
        applies=_always,
        value=_result_limited,
        attrs=_result_limited_attrs,
    ),
    HygriskBinaryDescription(
        key="condensation_possible",
        device_class=BinarySensorDeviceClass.MOISTURE,
        entity_category=_DIAG,
        applies=_c_capable,
        value=_condensation_possible,
        attrs=_condensation_possible_attrs,
    ),
    HygriskBinaryDescription(
        key="ventilation_adding_moisture",
        entity_category=_DIAG,
        applies=lambda coord, rt: rt.cfg.space_type == "crawl_space" and coord.outdoor_humidity_entity is not None,
        value=_result_attr("vent_adding_moisture"),
        attrs=_vent_attrs,
    ),
    HygriskBinaryDescription(
        key="outdoor_air_drier",
        entity_category=_DIAG,
        applies=lambda coord, _rt: coord.outdoor_humidity_entity is not None,
        value=_result_attr("outdoor_air_drier"),
    ),
    HygriskBinaryDescription(
        key="duct_condensation",
        device_class=BinarySensorDeviceClass.MOISTURE,
        entity_category=_DIAG,
        applies=lambda _c, rt: DUCT_PROBE in rt.sources,
        value=_duct,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HygriskConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    data = entry.runtime_data
    coord = data.coordinator
    for rt in coord.spaces.values():
        async_add_entities(
            [HygriskBinarySensor(coord, rt, d, data.version) for d in SPACE_BINARY if d.applies(coord, rt)],
            config_subentry_id=rt.subentry_id,
        )


class HygriskBinarySensor(HygriskEntity, BinarySensorEntity):
    entity_description: HygriskBinaryDescription

    @property
    def available(self) -> bool:
        return self.entity_description.value(self)[0]

    @property
    def is_on(self) -> bool | None:
        available, on = self.entity_description.value(self)
        return on if available else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs
        if fn is None or not self.available:
            return None
        return fn(self)
