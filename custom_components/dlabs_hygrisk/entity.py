"""Base entity and devices (spec HA §7.10, §7.11.4, §7.12).

- One site device (``entry_id``) and one device per space subentry (``subentry_id``),
  both SERVICE devices from Directive Labs; space devices link to the site device.
- Unique IDs: ``f"{subentry_id}_{key}"`` and ``f"{entry_id}_{key}"``. Keys never change.
- ``_attr_has_entity_name`` with ``translation_key = key``; names live in strings.json.
- HA converts the state only. Absolute-temperature attributes are written in the entity's
  display unit with a ``unit`` attribute; temperature differences use ×1.8 with no offset.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, UnitOfTemperature
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import DOMAIN, MANUFACTURER

if TYPE_CHECKING:
    from .coordinator import HygriskCoordinator, SpaceRuntime

# Device model labels (HA §7.10: model = English type label, model_id = type key).
SPACE_MODEL = {
    "room": "Room",
    "bathroom": "Bathroom",
    "below_grade": "Basement or below-grade space",
    "crawl_space": "Crawl space",
    "attic": "Attic",
    "garage": "Garage",
}
SITE_MODEL = "Homedial Mold Risk site"


@dataclass(frozen=True, kw_only=True)
class HygriskEntityDescription(EntityDescription):
    """Which spaces get the entity (None: site entity)."""

    applies: Callable[[HygriskCoordinator, SpaceRuntime], bool] | None = None


def site_device(entry: ConfigEntry, version: str | None) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        entry_type=DeviceEntryType.SERVICE,
        manufacturer=MANUFACTURER,
        model=SITE_MODEL,
        sw_version=version,
    )


def space_device(entry: ConfigEntry, rt: SpaceRuntime, version: str | None) -> DeviceInfo:
    space_type = rt.cfg.space_type
    return DeviceInfo(
        identifiers={(DOMAIN, rt.subentry_id)},
        name=rt.subentry.title,
        entry_type=DeviceEntryType.SERVICE,
        manufacturer=MANUFACTURER,
        model=SPACE_MODEL[space_type],
        model_id=space_type,
        sw_version=version,
    )  # linked to the site device after setup (link_space_devices): via_device is deprecated


class HygriskEntity(Entity):
    """Reads a coordinator snapshot; updates when the coordinator notifies."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: HygriskEntityDescription

    def __init__(
        self,
        coordinator: HygriskCoordinator,
        rt: SpaceRuntime | None,
        description: HygriskEntityDescription,
        version: str | None,
    ) -> None:
        self.coordinator = coordinator
        self.rt = rt
        self.entity_description = description
        self._attr_translation_key = description.key
        entry = coordinator.entry
        if rt is None:
            self._attr_unique_id = f"{entry.entry_id}_{description.key}"
            self._attr_device_info = site_device(entry, version)
        else:
            self._attr_unique_id = f"{rt.subentry_id}_{description.key}"
            self._attr_device_info = space_device(entry, rt, version)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))
        # The user's unit system can change: rewrite converted attributes and deltas.
        self.async_on_remove(self.hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, self._on_core_config))

    @callback
    def _on_core_config(self, _event: Event) -> None:
        self.async_write_ha_state()

    # --- unit helpers (HA §7.12) -------------------------------------------------------------
    @property
    def system_temperature_unit(self) -> str:
        return self.hass.config.units.temperature_unit

    def absolute_attrs(self, values: Mapping[str, float | None], unit: str | None = None) -> dict[str, Any]:
        """°C attributes converted to ``unit`` (default: this entity's display unit), plus
        ``unit``. An absolute conversion, not the ×1.8 delta rule."""
        target = unit or getattr(self, "unit_of_measurement", None) or self.system_temperature_unit
        out: dict[str, Any] = {
            k: None if v is None else TemperatureConverter.convert(v, UnitOfTemperature.CELSIUS, target)
            for k, v in values.items()
        }
        out["unit"] = target
        return out


def link_space_devices(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Link each space device to the site device (HA §7.10) through the registry, which
    works from HA 2025.11 on without the deprecated ``via_device`` device-info key."""
    reg = dr.async_get(hass)
    site = get_device(reg, entry.entry_id, entry.entry_id)
    if site is None:
        return
    for sub_id in entry.subentries:
        dev = get_device(reg, sub_id, entry.entry_id)
        if dev is not None and dev.via_device_id != site.id:
            reg.async_update_device(dev.id, via_device_id=site.id)


def get_device(reg: dr.DeviceRegistry, ident: str, entry_id: str) -> dr.DeviceEntry | None:
    """This integration's device by identifier: the per-entry lookup where HA has it
    (2026.10+); ``async_get_device`` is deprecated there and the only option on 2025.11."""
    by_identifier = getattr(reg, "async_get_device_by_identifier", None)
    if by_identifier is not None:
        return by_identifier((DOMAIN, ident), entry_id)
    return reg.async_get_device(identifiers={(DOMAIN, ident)})
