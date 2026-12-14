"""Coordinator and entity tests (spec HA §7.11-§7.16; Test T4 H-5, H-7, H-9, H-11, H-13, H-14).

Time is driven with the ``freezer`` fixture and ``async_fire_time_changed``; no real sleeps.
Entity IDs use the ``mw_test_`` prefix and values are generic synthetic numbers.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.repairs import repairs_flow_manager
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, PERCENTAGE, STATE_UNAVAILABLE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.dlabs_hygrisk.const import DOMAIN, SUBENTRY_SPACE
from custom_components.dlabs_hygrisk.core import const as c
from custom_components.dlabs_hygrisk.core.psychro import dew_point, vapor_pressure
from custom_components.dlabs_hygrisk.entity import get_device

from .conftest import RH_AIR, T_AIR

START = datetime(2031, 1, 1, tzinfo=UTC)  # any instant on an hour boundary; no calendar logic
T_AIR_F = "sensor.mw_test_air_temperature_f"


def _space(title: str, t: str = T_AIR, rh: str = RH_AIR, **extra: Any) -> ConfigSubentryData:
    data = {
        "space_type": "room",
        "air_temperature": t,
        "air_humidity": rh,
        "exterior_surface": "no",
        "ground_contact": "none",
        "material_class": "sensitive",
        "decline_coefficient": "ashrae_default",
        **extra,
    }
    return ConfigSubentryData(data=data, subentry_type=SUBENTRY_SPACE, title=title, unique_id=None)


def _set_air(hass: HomeAssistant, t: float, rh: float, t_entity: str = T_AIR, unit: str = "°C") -> None:
    hass.states.async_set(t_entity, str(t), {"unit_of_measurement": unit, "device_class": "temperature"})
    hass.states.async_set(RH_AIR, str(rh), {"unit_of_measurement": PERCENTAGE, "device_class": "humidity"})


async def _setup(hass: HomeAssistant, *spaces: ConfigSubentryData, **site: Any) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Site",
        data={"name": "Site", "outdoor_temperature": None, "outdoor_humidity": None, **site},
        subentries_data=list(spaces),
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float) -> None:
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def _run_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hours: int, t: float, rh: float, **kw: Any
) -> None:
    """Report every 20 minutes (a small alternating change, so nothing looks frozen) and let
    the heartbeat close each hour."""
    steps = c.HOUR_S.value // (c.HEARTBEAT_S.value * 20)
    for i in range(hours * steps):
        wiggle = (i % 2) * 1e-6
        _set_air(hass, t + wiggle, rh, **kw)
        for _ in range(20):
            await _tick(hass, freezer, c.HEARTBEAT_S.value)


def _eid(hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str, title: str = "Space A") -> str:
    sub = next(s for s in entry.subentries.values() if s.title == title)
    eid = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{sub.subentry_id}_{key}")
    assert eid is not None, key
    return eid


@pytest.fixture
def at_start(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(START)
    return freezer


async def test_entities_created_and_instant_outputs_wait_for_first_hour(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    risk = hass.states.get(_eid(hass, entry, "sensor", "mold_risk"))
    assert risk.state == STATE_UNAVAILABLE  # nothing in the Store yet
    assert hass.states.get(_eid(hass, entry, "sensor", "surface_temperature")).state == STATE_UNAVAILABLE
    assert hass.states.get(_eid(hass, entry, "binary_sensor", "data_problem")).state == "off"
    assert hass.states.get(_eid(hass, entry, "sensor", "confidence")).state == "none"
    # An interior room has no cautious series and no calibrated factor (D-05).
    reg = er.async_get(hass)
    sub = next(iter(entry.subentries.values()))
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{sub.subentry_id}_index_cautious") is None
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{sub.subentry_id}_calibrated_factor") is None
    # The space device hangs off the site device (HA §7.10), with no suggested area.
    devices = dr.async_get(hass)
    site = get_device(devices, entry.entry_id, entry.entry_id)
    space = get_device(devices, sub.subentry_id, entry.entry_id)
    assert space.via_device_id == site.id and space.model_id == "room" and space.suggested_area is None


async def test_first_hour_closes_with_verdict_and_surface_outputs(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    risk = hass.states.get(_eid(hass, entry, "sensor", "mold_risk"))
    assert risk.state == "low"
    assert risk.attributes["reason"] == "interior_room_air"
    assert risk.attributes["band_source"] == "room_air"
    assert "air_only" in risk.attributes["reason_codes"]
    index = hass.states.get(_eid(hass, entry, "sensor", "mold_index"))
    assert float(index.state) == 0.0 and index.attributes["series"] == "estimate"
    assert index.attributes["model_uncertainty"] == "authors_lab_estimate"
    ts = float(hass.states.get(_eid(hass, entry, "sensor", "surface_temperature")).state)
    assert ts == pytest.approx(21.0, abs=1e-5)
    td = float(hass.states.get(_eid(hass, entry, "sensor", "dew_point")).state)
    assert td == pytest.approx(dew_point(vapor_pressure(21.0, 55.0)), abs=1e-4)
    assert hass.states.get(_eid(hass, entry, "sensor", "advice")).state == "low_keep_monitoring"
    assert hass.states.get(_eid(hass, entry, "sensor", "confidence")).state == "medium"
    limited = hass.states.get(_eid(hass, entry, "binary_sensor", "result_limited"))
    assert limited.state == "off" and "history_short" in limited.attributes["flags"]


async def test_air_invalid_makes_risk_unavailable_within_one_heartbeat(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    hass.states.async_set(T_AIR, STATE_UNAVAILABLE)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    assert hass.states.get(_eid(hass, entry, "sensor", "mold_risk")).state == STATE_UNAVAILABLE
    assert hass.states.get(_eid(hass, entry, "sensor", "mold_index")).state == STATE_UNAVAILABLE
    assert hass.states.get(_eid(hass, entry, "sensor", "surface_temperature")).state == STATE_UNAVAILABLE
    problem = hass.states.get(_eid(hass, entry, "binary_sensor", "data_problem"))
    assert problem.state == "on"
    assert problem.attributes["inputs"] == ["air_t"] and problem.attributes["codes"] == ["input_invalid"]
    assert hass.states.get(_eid(hass, entry, "sensor", "advice")).state == "fix_air_sensor"
    assert hass.states.get(_eid(hass, entry, "sensor", "confidence")).state == "none"


async def test_wrong_unit_is_invalid_never_zero(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    hass.states.async_set(T_AIR, "21.0", {"unit_of_measurement": "lx"})
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    problem = hass.states.get(_eid(hass, entry, "binary_sensor", "data_problem"))
    assert problem.state == "on" and problem.attributes["inputs"] == ["air_t"]


async def test_unit_identity_celsius_fahrenheit(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """The same air in °C and in °F gives the same index (≤ 1e-9; Test T3.1 in HA)."""
    t_c, rh = 25.0, 92.0
    t_f = t_c * 1.8 + 32
    _set_air(hass, t_c, rh)
    _set_air(hass, t_f, rh, t_entity=T_AIR_F, unit=UnitOfTemperature.FAHRENHEIT)
    entry = await _setup(hass, _space("Space A"), _space("Space B", t=T_AIR_F))
    steps = c.HOUR_S.value // (c.HEARTBEAT_S.value * 20)
    for i in range(3 * steps):
        wiggle = (i % 2) * 1e-6
        _set_air(hass, t_c + wiggle, rh)
        _set_air(hass, (t_c + wiggle) * 1.8 + 32, rh, t_entity=T_AIR_F, unit=UnitOfTemperature.FAHRENHEIT)
        for _ in range(20):
            await _tick(hass, at_start, c.HEARTBEAT_S.value)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    m_a = float(hass.states.get(_eid(hass, entry, "sensor", "mold_index", "Space A")).state)
    m_b = float(hass.states.get(_eid(hass, entry, "sensor", "mold_index", "Space B")).state)
    assert m_a > 0.0
    assert m_a == pytest.approx(m_b, abs=1e-9)


async def test_delta_margin_us_customary(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """A temperature difference converts ×1.8 with no offset (D-08; HA §7.12)."""
    hass.config.units = US_CUSTOMARY_SYSTEM
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    margin = hass.states.get(_eid(hass, entry, "sensor", "dew_point_margin"))
    expected_k = 21.0 - dew_point(vapor_pressure(21.0, 55.0))
    assert float(margin.state) == pytest.approx(expected_k * 1.8, abs=1e-3)
    assert margin.attributes["unit_of_measurement"] == UnitOfTemperature.FAHRENHEIT
    assert margin.attributes["device_class"] == SensorDeviceClass.TEMPERATURE_DELTA  # O-14
    dew = hass.states.get(_eid(hass, entry, "sensor", "dew_point"))
    assert dew.attributes["unit"] == UnitOfTemperature.FAHRENHEIT  # attributes follow the display unit
    assert dew.attributes["low"] < float(dew.state) < dew.attributes["high"]


async def test_delta_device_class_user_unit_and_unit_system(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    """O-14 adopted (HA §7.12 amendment): differences are native °C with TEMPERATURE_DELTA
    (never TEMPERATURE) and the unit system's unit suggested at first registration. The
    native unit never changes, so statistics see no unit change (O-39); HA converts any
    display unit with its delta converter (×1.8 for °F, no offset)."""
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    eid = _eid(hass, entry, "sensor", "dew_point_margin")
    expected_k = 21.0 - dew_point(vapor_pressure(21.0, 55.0))
    margin = hass.states.get(eid)
    assert margin.attributes["device_class"] == SensorDeviceClass.TEMPERATURE_DELTA
    assert margin.attributes["unit_of_measurement"] == UnitOfTemperature.CELSIUS
    assert float(margin.state) == pytest.approx(expected_k, abs=1e-3)

    # A later unit-system change keeps the registered unit; the user picks another in the
    # entity settings, and HA converts it as a difference.
    hass.config.units = US_CUSTOMARY_SYSTEM
    hass.bus.async_fire(EVENT_CORE_CONFIG_UPDATE)
    await hass.async_block_till_done()
    assert hass.states.get(eid).attributes["unit_of_measurement"] == UnitOfTemperature.CELSIUS
    er.async_get(hass).async_update_entity_options(eid, "sensor", {"unit_of_measurement": UnitOfTemperature.FAHRENHEIT})
    await hass.async_block_till_done()
    margin = hass.states.get(eid)
    assert margin.attributes["unit_of_measurement"] == UnitOfTemperature.FAHRENHEIT
    assert float(margin.state) == pytest.approx(expected_k * 1.8, abs=1e-3)  # never + 32
    er.async_get(hass).async_update_entity_options(eid, "sensor", {"unit_of_measurement": UnitOfTemperature.KELVIN})
    await hass.async_block_till_done()
    assert float(hass.states.get(eid).state) == pytest.approx(expected_k, abs=1e-3)  # never + 273.15


async def test_store_round_trip_seeds_index(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory, hass_storage: dict[str, Any]
) -> None:
    _set_air(hass, 25.0, 92.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 2, 25.0, 92.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    before = float(hass.states.get(_eid(hass, entry, "sensor", "mold_index")).state)
    assert before > 0.0
    assert f"{DOMAIN}.{entry.entry_id}" in hass_storage
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    after = hass.states.get(_eid(hass, entry, "sensor", "mold_index"))
    assert float(after.state) == pytest.approx(before, abs=1e-12)  # seeded from the Store
    assert hass.states.get(_eid(hass, entry, "sensor", "mold_risk")).state != STATE_UNAVAILABLE
    # Instantaneous outputs wait for the first hour after the restart (canonical §H).
    assert hass.states.get(_eid(hass, entry, "sensor", "surface_temperature")).state == STATE_UNAVAILABLE


@pytest.mark.parametrize(
    ("stored", "issue_key"),
    [
        ({"version": 2, "minor_version": 1, "key": "k", "data": {}}, "store_unreadable_newer"),
        ({"version": 1, "minor_version": 2, "key": "k", "data": {}}, "store_unreadable_newer"),
        ({"version": 1, "minor_version": 1, "key": "k", "data": {"site": "garbage"}}, "store_unreadable"),
    ],
)
async def test_unreadable_store_is_never_overwritten(
    hass: HomeAssistant,
    at_start: FrozenDateTimeFactory,
    hass_storage: dict[str, Any],
    stored: dict[str, Any],
    issue_key: str,
) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Site",
        data={"name": "Site", "outdoor_temperature": None, "outdoor_humidity": None},
        subentries_data=[_space("Space A")],
    )
    key = f"{DOMAIN}.{entry.entry_id}"
    hass_storage[key] = dict(stored)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"store_unreadable_{entry.entry_id}")
    assert issue is not None and issue.translation_key == issue_key
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    assert hass.states.get(_eid(hass, entry, "sensor", "mold_risk")).state == STATE_UNAVAILABLE
    assert hass.states.get(_eid(hass, entry, "sensor", "mold_index")).state == STATE_UNAVAILABLE
    assert hass_storage[key] == stored  # never written
    await hass.config_entries.async_unload(entry.entry_id)
    assert hass_storage[key] == stored


async def test_reset_button_needs_confirmation(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory, hass_storage: dict[str, Any]
) -> None:
    assert await async_setup_component(hass, "repairs", {})
    _set_air(hass, 25.0, 92.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 2, 25.0, 92.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    index_id = _eid(hass, entry, "sensor", "mold_index")
    assert float(hass.states.get(index_id).state) > 0.0
    reg = er.async_get(hass)
    button_id = _eid(hass, entry, "button", "reset_index")
    reg.async_update_entity(button_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await hass.services.async_call("button", "press", {"entity_id": button_id}, blocking=True)
    await hass.services.async_call("button", "press", {"entity_id": button_id}, blocking=True)
    sub = next(iter(entry.subentries.values()))
    issue_id = f"confirm_reset_{sub.subentry_id}"
    issues = [i for i in ir.async_get(hass).issues.values() if i.domain == DOMAIN]
    assert [i.issue_id for i in issues] == [issue_id]  # pressing twice does not duplicate
    assert float(hass.states.get(index_id).state) > 0.0  # the press alone reset nothing
    manager = repairs_flow_manager(hass)
    flow = await manager.async_init(DOMAIN, data={"issue_id": issue_id})
    assert flow["step_id"] == "confirm"
    result = await manager.async_configure(flow["flow_id"], {})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert float(hass.states.get(index_id).state) == 0.0
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
