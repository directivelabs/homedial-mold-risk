"""Shared behavior of the fake entities: value, availability, reporting interval, rounding."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util.unit_conversion import TemperatureConverter


class FakeMixin:
    """Mixed into SensorEntity / WeatherEntity. ``_value`` is in ``_unit``."""

    hass: HomeAssistant
    _value: float
    _unit: str
    _interval: int
    _rounded: bool = False
    _unavailable: bool = False
    _unsub: Callable[[], None] | None = None

    def published(self) -> float:
        return round(self._value, 1) if self._rounded else self._value

    @callback
    def _start_timer(self) -> None:
        if self._unsub is not None:
            self._unsub()
            self._unsub = None
        if self._interval > 0:
            # Cancelled on shutdown: YAML-platform entities are not removed when Home Assistant
            # stops, so the timer must not outlive it.
            self._unsub = async_track_time_interval(
                self.hass, self._tick, timedelta(seconds=self._interval), cancel_on_shutdown=True
            )

    @callback
    def _tick(self, _now) -> None:
        self.async_write_ha_state()  # same state again: moves last_reported only

    async def async_added_to_hass(self) -> None:
        self.hass.data["mw_test_fake"][self.entity_id] = self
        self._start_timer()

    async def async_will_remove_from_hass(self) -> None:
        if self._unsub is not None:
            self._unsub()
        self.hass.data["mw_test_fake"].pop(self.entity_id, None)

    @property
    def available(self) -> bool:
        return not self._unavailable

    def set_value(self, value: float, unit: str | None) -> None:
        self._unavailable = False
        self._value = float(value)
        if unit is not None:
            self._unit = unit
        self.async_write_ha_state()

    def set_physical(self, celsius: float) -> None:
        value = celsius if self._unit in ("°C", "%") else TemperatureConverter.convert(celsius, "°C", self._unit)
        self.set_value(value, None)

    def set_unavailable(self) -> None:
        self._unavailable = True
        self.async_write_ha_state()

    def set_interval(self, seconds: int) -> None:
        """0 = silent: no further writes until the next set_value."""
        self._interval = int(seconds)
        self._start_timer()

    def set_rounded(self, rounded: bool) -> None:
        self._rounded = bool(rounded)
        self.async_write_ha_state()
