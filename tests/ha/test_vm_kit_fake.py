"""The VM test kit's fake sensors (spec Test T7) behave as the scenarios need.

The fake integration lives in ``vm_kit/custom_components/mw_test_fake`` (never shipped). A
fixture adds that folder to ``custom_components.__path__`` for these tests only, so Home
Assistant's loader finds it.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util.unit_conversion import TemperatureConverter
from pytest_homeassistant_custom_component.common import async_fire_time_changed

VM_KIT_COMPONENTS = Path(__file__).resolve().parents[2] / "vm_kit" / "custom_components"


@pytest.fixture(autouse=True)
def fake_integration_path(monkeypatch: pytest.MonkeyPatch) -> None:
    import custom_components  # a regular or a namespace package, depending on test order

    monkeypatch.setattr(custom_components, "__path__", [*custom_components.__path__, str(VM_KIT_COMPONENTS)])


DOMAIN = "mw_test_fake"
CONFIG = {
    DOMAIN: {
        "sensors": [
            {"key": "room_t", "kind": "temperature", "unit": "°F", "value": 68.9, "interval": 600},
            {"key": "twin_t", "kind": "temperature", "unit": "°C", "value": 20.5, "interval": 600},
            {"key": "kelvin_t", "kind": "temperature", "unit": "K", "value": 293.65, "interval": 600},
            {"key": "room_rh", "kind": "humidity", "unit": "%", "value": 61.3, "interval": 0},
        ],
        "weather": [{"key": "weather", "unit": "°C", "temperature": 4.3, "humidity": 80, "interval": 600}],
    }
}


async def _setup(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, DOMAIN, CONFIG)
    await hass.async_block_till_done()


async def _call(hass: HomeAssistant, service: str, **data) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def test_each_entity_keeps_its_own_unit(hass: HomeAssistant) -> None:
    await _setup(hass)
    room = hass.states.get("sensor.mw_test_room_t")
    assert (room.state, room.attributes["unit_of_measurement"]) == ("68.9", "°F")
    assert hass.states.get("sensor.mw_test_kelvin_t").attributes["unit_of_measurement"] == "K"
    assert hass.states.get("sensor.mw_test_room_rh").attributes["unit_of_measurement"] == "%"
    weather = hass.states.get("weather.mw_test_weather")
    # The weather platform rounds to its precision (0.1 here): use sensors for exact twins.
    assert (weather.attributes["temperature"], weather.attributes["temperature_unit"]) == (4.3, "°C")


async def test_set_physical_twins_at_full_precision(hass: HomeAssistant) -> None:
    await _setup(hass)
    c = 21.123456789012345
    ids = ["sensor.mw_test_room_t", "sensor.mw_test_twin_t", "sensor.mw_test_kelvin_t"]
    await _call(hass, "set_physical", entity_id=ids, celsius=c)
    for entity_id in ids:
        st = hass.states.get(entity_id)
        back = TemperatureConverter.convert(float(st.state), st.attributes["unit_of_measurement"], "°C")
        assert back == pytest.approx(c, abs=1e-9)
    # Home Assistant writes a float sensor state with 15 significant digits.
    assert float(hass.states.get("sensor.mw_test_twin_t").state) == pytest.approx(c, rel=1e-14)


async def test_unavailable_and_back(hass: HomeAssistant) -> None:
    await _setup(hass)
    await _call(hass, "set_unavailable", entity_id=["sensor.mw_test_room_rh"])
    assert hass.states.get("sensor.mw_test_room_rh").state == STATE_UNAVAILABLE
    await _call(hass, "set_value", entity_id=["sensor.mw_test_room_rh"], value=55.5)
    assert hass.states.get("sensor.mw_test_room_rh").state == "55.5"


async def test_steady_interval_moves_last_reported_and_silence_stops_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await _setup(hass)
    entity_id = "sensor.mw_test_room_t"
    first = hass.states.get(entity_id)
    state, changed, reported = first.state, first.last_changed, first.last_reported  # State is updated in place
    freezer.tick(timedelta(seconds=601))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    steady = hass.states.get(entity_id)
    assert (steady.state, steady.last_changed) == (state, changed)
    assert steady.last_reported > reported
    await _call(hass, "set_interval", entity_id=[entity_id], seconds=0)
    before = hass.states.get(entity_id).last_reported
    freezer.tick(timedelta(hours=3))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).last_reported == before


async def test_rounded_mode(hass: HomeAssistant) -> None:
    await _setup(hass)
    await _call(hass, "set_value", entity_id=["sensor.mw_test_twin_t"], value=20.4567)
    await _call(hass, "set_rounded", entity_id=["sensor.mw_test_twin_t"], rounded=True)
    assert hass.states.get("sensor.mw_test_twin_t").state == "20.5"


async def test_unknown_target_is_rejected(hass: HomeAssistant) -> None:
    await _setup(hass)
    with pytest.raises(Exception, match="not a fake entity"):
        await _call(hass, "set_unavailable", entity_id=["sensor.mw_test_missing"])


async def test_kit_configuration_yaml_loads(hass: HomeAssistant) -> None:
    """The runbook's configuration.yaml sets up every fake it names."""
    import yaml

    conf = yaml.safe_load((VM_KIT_COMPONENTS.parent / "configuration.yaml").read_text(encoding="utf-8"))
    assert await async_setup_component(hass, DOMAIN, conf)
    await hass.async_block_till_done()
    for item in conf[DOMAIN]["sensors"]:
        st = hass.states.get(f"sensor.mw_test_{item['key']}")
        assert st is not None and st.attributes["unit_of_measurement"] == item["unit"], item["key"]
    assert hass.states.get("weather.mw_test_weather") is not None
