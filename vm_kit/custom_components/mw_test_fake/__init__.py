"""Fake sensors for the Hygrisk VM test kit (spec Test T7). Test use only.

Never install this on a real Home Assistant. It creates sensors and weather entities whose
values and reporting behavior are set by actions, so the VM scenarios can drive the
integration under test:

- report in °C, °F or K (each entity keeps its own unit; ``suggested_unit_of_measurement``
  stops Home Assistant converting it to the unit system);
- go unavailable (``set_unavailable``);
- stop reporting (``set_interval`` with 0 seconds: no further state writes at all);
- freeze at a value (keep the value and keep reporting: the default behavior);
- report on a set interval while steady (``set_interval``: the unchanged state is written
  again, which moves ``last_reported``);
- the most precision Home Assistant writes (15 significant digits for a sensor; the weather
  platform rounds to 0.1), or a rounded mode (0.1).

Twins: ``set_physical`` sets one physical temperature (°C) on several entities; each entity
converts it to its own unit with Home Assistant's ``TemperatureConverter`` at full precision.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.const import CONF_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.typing import ConfigType

DOMAIN = "mw_test_fake"
UNITS = ("°C", "°F", "K", "%")

SENSOR_SCHEMA = vol.Schema(
    {
        vol.Required("key"): cv.slug,
        vol.Required("kind"): vol.In(("temperature", "humidity")),
        vol.Required("unit"): vol.In(UNITS),
        vol.Required("value"): vol.Coerce(float),
        vol.Optional("interval", default=600): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
WEATHER_SCHEMA = vol.Schema(
    {
        vol.Required("key"): cv.slug,
        vol.Required("unit"): vol.In(("°C", "°F", "K")),
        vol.Required("temperature"): vol.Coerce(float),
        vol.Optional("humidity"): vol.Coerce(float),
        vol.Optional("interval", default=600): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Optional("sensors", default=[]): [SENSOR_SCHEMA],
                vol.Optional("weather", default=[]): [WEATHER_SCHEMA],
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)

TARGET = {vol.Required(CONF_ENTITY_ID): cv.entity_ids}


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    conf = config.get(DOMAIN, {"sensors": [], "weather": []})
    hass.data[DOMAIN] = {}  # entity_id -> fake entity
    await async_load_platform(hass, Platform.SENSOR, DOMAIN, conf["sensors"], config)
    await async_load_platform(hass, Platform.WEATHER, DOMAIN, conf["weather"], config)

    def _targets(call: ServiceCall) -> list[Any]:
        fakes = hass.data[DOMAIN]
        missing = [e for e in call.data[CONF_ENTITY_ID] if e not in fakes]
        if missing:
            raise vol.Invalid(f"not a fake entity: {', '.join(missing)}")
        return [fakes[e] for e in call.data[CONF_ENTITY_ID]]

    async def set_value(call: ServiceCall) -> None:
        for fake in _targets(call):
            fake.set_value(call.data["value"], call.data.get("unit"))

    async def set_physical(call: ServiceCall) -> None:
        for fake in _targets(call):
            fake.set_physical(call.data["celsius"])

    async def set_unavailable(call: ServiceCall) -> None:
        for fake in _targets(call):
            fake.set_unavailable()

    async def set_interval(call: ServiceCall) -> None:
        for fake in _targets(call):
            fake.set_interval(call.data["seconds"])

    async def set_rounded(call: ServiceCall) -> None:
        for fake in _targets(call):
            fake.set_rounded(call.data["rounded"])

    hass.services.async_register(
        DOMAIN,
        "set_value",
        set_value,
        vol.Schema({**TARGET, vol.Required("value"): vol.Coerce(float), vol.Optional("unit"): vol.In(UNITS)}),
    )
    hass.services.async_register(
        DOMAIN, "set_physical", set_physical, vol.Schema({**TARGET, vol.Required("celsius"): vol.Coerce(float)})
    )
    hass.services.async_register(DOMAIN, "set_unavailable", set_unavailable, vol.Schema(TARGET))
    hass.services.async_register(
        DOMAIN,
        "set_interval",
        set_interval,
        vol.Schema({**TARGET, vol.Required("seconds"): vol.All(vol.Coerce(int), vol.Range(min=0))}),
    )
    hass.services.async_register(
        DOMAIN, "set_rounded", set_rounded, vol.Schema({**TARGET, vol.Required("rounded"): cv.boolean})
    )
    return True
