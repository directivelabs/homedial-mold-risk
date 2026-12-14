"""Fake temperature and humidity sensors (entity IDs ``sensor.mw_test_<key>``)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .fake import FakeMixin


async def async_setup_platform(
    hass: HomeAssistant, config: Any, add: AddEntitiesCallback, discovery_info: list[dict] | None = None
) -> None:
    add([FakeSensor(conf) for conf in discovery_info or []])


class FakeSensor(FakeMixin, SensorEntity):
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, conf: dict[str, Any]) -> None:
        key = conf["key"]
        self.entity_id = f"sensor.mw_test_{key}"
        self._attr_unique_id = f"mw_test_fake_{key}"
        self._attr_name = f"mw_test {key}"
        self._kind = conf["kind"]
        self._attr_device_class = (
            SensorDeviceClass.TEMPERATURE if self._kind == "temperature" else SensorDeviceClass.HUMIDITY
        )
        self._value = float(conf["value"])
        self._unit = conf["unit"]
        self._interval = int(conf["interval"])
        # Keep the entity's own unit: Home Assistant would otherwise convert temperatures to
        # the unit system, and the kit must show the integration a °F, °C or K state.
        self._attr_suggested_unit_of_measurement = self._unit

    @property
    def native_unit_of_measurement(self) -> str:
        return self._unit

    @property
    def native_value(self) -> float:
        return self.published()
