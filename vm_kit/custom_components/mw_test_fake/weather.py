"""Fake weather entity (``weather.mw_test_<key>``): temperature in its own unit, optional humidity."""

from __future__ import annotations

from typing import Any

from homeassistant.components.weather import WeatherEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .fake import FakeMixin


async def async_setup_platform(
    hass: HomeAssistant, config: Any, add: AddEntitiesCallback, discovery_info: list[dict] | None = None
) -> None:
    add([FakeWeather(conf) for conf in discovery_info or []])


class FakeWeather(FakeMixin, WeatherEntity):
    _attr_should_poll = False
    _attr_condition = "cloudy"

    def __init__(self, conf: dict[str, Any]) -> None:
        key = conf["key"]
        self.entity_id = f"weather.mw_test_{key}"
        self._attr_unique_id = f"mw_test_fake_weather_{key}"
        self._attr_name = f"mw_test {key}"
        self._value = float(conf["temperature"])
        self._unit = conf["unit"]
        self._interval = int(conf["interval"])
        self._attr_humidity = conf.get("humidity")

    @property
    def native_temperature_unit(self) -> str:
        return self._unit

    @property
    def native_temperature(self) -> float:
        return self.published()
