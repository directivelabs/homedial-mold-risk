"""Reset button (spec HA §7.16, canonical §I).

A press alone never resets anything. It raises the fixable Repairs issue
``confirm_reset_<subentry_id>``; the index resets (all series) only when the user confirms
there. Pressing again does not duplicate the issue.
"""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HygriskConfigEntry
from .const import DOMAIN
from .entity import HygriskEntity, HygriskEntityDescription

ISSUE_CONFIRM_RESET = "confirm_reset_{subentry_id}"

RESET = HygriskEntityDescription(
    key="reset_index",
    entity_category=EntityCategory.CONFIG,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant, entry: HygriskConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    data = entry.runtime_data
    coord = data.coordinator
    for rt in coord.spaces.values():
        async_add_entities(
            [HygriskResetButton(coord, rt, RESET, data.version)],
            config_subentry_id=rt.subentry_id,
        )


class HygriskResetButton(HygriskEntity, ButtonEntity):
    async def async_press(self) -> None:
        rt = self.rt
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            ISSUE_CONFIRM_RESET.format(subentry_id=rt.subentry_id),
            is_fixable=True,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="confirm_reset",
            translation_placeholders={"space": rt.subentry.title},
            data={"entry_id": self.coordinator.entry.entry_id, "subentry_id": rt.subentry_id},
        )
