"""Homedial Mold Risk: surface mold-growth risk estimate for Home Assistant.

Setup (spec HA §7.5): one site config entry with one ``space`` subentry per space. One
update listener reloads the entry when its data, options or subentries change, so no
reload variant of the flow helpers is used anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import DOMAIN, PLATFORMS
from .coordinator import STORE_KEY, HygriskCoordinator
from .entity import link_space_devices
from .services import async_register_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


@dataclass
class HygriskData:
    coordinator: HygriskCoordinator
    version: str | None


type HygriskConfigEntry = ConfigEntry[HygriskData]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration (actions are registered here; HA §7.16)."""
    async_register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: HygriskConfigEntry) -> bool:
    """Set up one site entry."""
    integration = await async_get_integration(hass, DOMAIN)
    coordinator = HygriskCoordinator(hass, entry)
    await coordinator.async_setup()
    entry.runtime_data = HygriskData(coordinator, str(integration.version) if integration.version else None)

    async def _on_stop(_event: Event) -> None:
        await coordinator.async_shutdown(stopping=True)

    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _on_stop))
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    link_space_devices(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HygriskConfigEntry) -> bool:
    """Unload one site entry; the Store is written first (not at an HA stop: holds go on)."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.coordinator.async_shutdown(stopping=hass.is_stopping)
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: HygriskConfigEntry) -> None:
    """Remove the site Store file with the entry (HA §7.15)."""
    await Store(hass, 1, STORE_KEY.format(entry_id=entry.entry_id)).async_remove()


async def _async_update_listener(hass: HomeAssistant, entry: HygriskConfigEntry) -> None:
    """Reload on any data, options or subentry change (HA §7.5)."""
    await hass.config_entries.async_reload(entry.entry_id)
