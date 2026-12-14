"""Fixtures for the Home Assistant tests (pytest-homeassistant-custom-component).

Entity IDs used here carry the ``mw_test_`` prefix (CLAUDE.md §2.7, guard G-2).
"""

from __future__ import annotations

import pytest
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant

T_AIR = "sensor.mw_test_air_temperature"
RH_AIR = "sensor.mw_test_air_humidity"
T_OUT = "sensor.mw_test_outdoor_temperature"
RH_OUT = "sensor.mw_test_outdoor_humidity"
T_PROBE = "sensor.mw_test_probe"
WEATHER = "weather.mw_test_weather"
BAD_UNIT = "sensor.mw_test_bad_unit"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom_components/ in every test."""
    return


@pytest.fixture(autouse=True)
async def settle_before_teardown(hass: HomeAssistant):
    """Let scheduled work finish before Home Assistant stops. A subentry change reloads the
    entry in a task; a test that ends mid-reload let the new coordinator's heartbeat start
    after shutdown, a lingering timer on the latest HA test harness."""
    yield
    await hass.async_block_till_done()


@pytest.fixture
def sensors(hass: HomeAssistant) -> None:
    """Generic synthetic sensors (no site data)."""
    hass.states.async_set(
        T_AIR, "21.0", {"unit_of_measurement": UnitOfTemperature.CELSIUS, "device_class": "temperature"}
    )
    hass.states.async_set(RH_AIR, "55.0", {"unit_of_measurement": PERCENTAGE, "device_class": "humidity"})
    hass.states.async_set(
        T_OUT, "41.0", {"unit_of_measurement": UnitOfTemperature.FAHRENHEIT, "device_class": "temperature"}
    )
    hass.states.async_set(RH_OUT, "70.0", {"unit_of_measurement": PERCENTAGE, "device_class": "humidity"})
    hass.states.async_set(
        T_PROBE, "290.15", {"unit_of_measurement": UnitOfTemperature.KELVIN, "device_class": "temperature"}
    )
    hass.states.async_set(
        WEATHER, "cloudy", {"temperature": 5.0, "temperature_unit": UnitOfTemperature.CELSIUS, "humidity": 70}
    )
    hass.states.async_set(BAD_UNIT, "21.0", {"unit_of_measurement": "lx"})
