"""Repairs fix flows (spec HA §7.9, §7.15, §7.16; canonical §H, §I).

- ``entity_missing_<subentry_id>_<role>`` / ``invalid_unit_<subentry_id>_<role>`` and the
  site ``outdoor_missing_<entry_id>`` / ``outdoor_invalid_unit_<entry_id>``: pick a
  replacement entity (or remove the outdoor source); the update listener then reloads.

- ``confirm_reset_<subentry_id>``: raised by the reset button. Confirm resets every series
  of that space; cancelling or ignoring changes nothing.
- ``store_unreadable_<entry_id>``: the Store could not be read or is from a newer version.
  Confirm starts every series again from zero; until then nothing is written.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.helpers import selector

from .config_flow import validate_humidity_entity, validate_temperature_entity
from .const import (
    CONF_AIR_HUMIDITY,
    CONF_AIR_TEMPERATURE,
    CONF_DUCT_PROBE,
    CONF_EQUIPMENT_ENTITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PROBE,
    CONF_WOOD_MC,
    EQUIPMENT_DOMAINS,
)

if TYPE_CHECKING:
    from .coordinator import HygriskCoordinator

RESET_BY_BUTTON = "Mold index reset by button"


class _ConfirmFlow(RepairsFlow):
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    async def async_step_init(self, user_input: dict[str, str] | None = None) -> data_entry_flow.FlowResult:
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, str] | None = None) -> data_entry_flow.FlowResult:
        if user_input is not None:
            await self._apply()
            return self.async_create_entry(data={})
        return self.async_show_form(step_id="confirm")

    def _coordinator(self) -> HygriskCoordinator:
        entry = self.hass.config_entries.async_get_entry(self._data["entry_id"])
        if entry is None or not hasattr(entry, "runtime_data"):
            raise data_entry_flow.AbortFlow("entry_not_loaded")
        return entry.runtime_data.coordinator

    async def _apply(self) -> None:
        raise NotImplementedError


class ConfirmResetFlow(_ConfirmFlow):
    async def _apply(self) -> None:
        await self._coordinator().async_reset(self._data["subentry_id"], RESET_BY_BUTTON)


class StoreUnreadableFlow(_ConfirmFlow):
    async def _apply(self) -> None:
        await self._coordinator().async_start_from_zero()


ROLE_KEYS = {
    "air_t": CONF_AIR_TEMPERATURE,
    "air_rh": CONF_AIR_HUMIDITY,
    "probe": CONF_PROBE,
    "duct_probe": CONF_DUCT_PROBE,
    "wood_mc": CONF_WOOD_MC,
    "equipment": CONF_EQUIPMENT_ENTITY,
    "outdoor_t": CONF_OUTDOOR_TEMPERATURE,
}
PERCENT_ROLES = ("air_rh", "wood_mc")
REMOVE = "remove_outdoor_source"


class ReplaceEntityFlow(RepairsFlow):
    """Pick a replacement entity for one role; the entry reloads through its listener."""

    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        return await self.async_step_pick()

    def _schema(self) -> vol.Schema:
        role = self._data["role"]
        if role == "equipment":
            sel = selector.EntitySelector(selector.EntitySelectorConfig(domain=list(EQUIPMENT_DOMAINS)))
        elif role == "outdoor_t":
            sel = selector.EntitySelector(selector.EntitySelectorConfig(domain=["sensor", "weather"]))
        elif role in PERCENT_ROLES:
            sel = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
        else:
            sel = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="temperature"))
        fields: dict[Any, Any] = {vol.Optional("entity"): sel}
        if role == "outdoor_t":
            fields[vol.Optional(REMOVE, default=False)] = selector.BooleanSelector()
        return vol.Schema(fields)

    def _valid(self, entity_id: str) -> bool:
        role = self._data["role"]
        if role == "equipment":
            return True
        if role in PERCENT_ROLES:
            return validate_humidity_entity(self.hass, entity_id)
        return validate_temperature_entity(self.hass, entity_id, allow_weather=role == "outdoor_t")

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> data_entry_flow.FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            entity_id = user_input.get("entity")
            remove = bool(user_input.get(REMOVE))
            if not remove and not entity_id:
                errors["entity"] = "entity_required"
            elif entity_id and not self._valid(entity_id):
                errors["entity"] = "invalid_unit"
            else:
                self._apply(None if remove else entity_id)
                return self.async_create_entry(data={})
        return self.async_show_form(step_id="pick", data_schema=self._schema(), errors=errors)

    def _apply(self, entity_id: str | None) -> None:
        entries = self.hass.config_entries
        entry = entries.async_get_entry(self._data["entry_id"])
        if entry is None:
            raise data_entry_flow.AbortFlow("entry_not_loaded")
        key = ROLE_KEYS[self._data["role"]]
        sub_id = self._data.get("subentry_id")
        if sub_id is None:
            entries.async_update_entry(entry, data={**entry.data, key: entity_id})
            return
        sub = entry.subentries[sub_id]
        entries.async_update_subentry(entry, sub, data={**sub.data, key: entity_id})


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    if issue_id.startswith("confirm_reset_"):
        return ConfirmResetFlow(data or {})
    if issue_id.startswith("store_unreadable_"):
        return StoreUnreadableFlow(data or {})
    if issue_id.startswith(("entity_missing_", "invalid_unit_", "outdoor_missing_", "outdoor_invalid_unit_")):
        return ReplaceEntityFlow(data or {})
    raise ValueError(f"unknown issue {issue_id}")
