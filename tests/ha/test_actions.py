"""Actions, Repairs and diagnostics (spec HA §7.9, §7.16, §7.18; Test H-16 to H-20)."""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
import voluptuous as vol
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.repairs import repairs_flow_manager
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

from custom_components.dlabs_hygrisk.const import DOMAIN
from custom_components.dlabs_hygrisk.core import const as c
from custom_components.dlabs_hygrisk.diagnostics import async_get_config_entry_diagnostics
from custom_components.dlabs_hygrisk.entity import get_device

from .conftest import RH_AIR, T_AIR, T_OUT
from .test_entities import START, _eid, _run_hours, _set_air, _setup, _space, _tick

ENTITY_ID = re.compile(r"\b[a-z_]+\.[a-z0-9_]+\b")


@pytest.fixture
def at_start(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(START)
    return freezer


def _device(hass: HomeAssistant, entry, title: str = "Space A") -> str:
    sub = next(s for s in entry.subentries.values() if s.title == title)
    return get_device(dr.async_get(hass), sub.subentry_id, entry.entry_id).id


def _set_outdoor(hass: HomeAssistant, t: float) -> None:
    hass.states.async_set(T_OUT, str(t), {"unit_of_measurement": "°C", "device_class": "temperature"})


async def _exterior_room(hass: HomeAssistant, at_start: FrozenDateTimeFactory, hours: int = 2):
    _set_air(hass, 20.0, 50.0)
    _set_outdoor(hass, 0.0)
    entry = await _setup(
        hass,
        _space("Space A", exterior_surface="yes", spot_preset="open_exterior_wall"),
        outdoor_temperature=T_OUT,
    )
    for _ in range(hours):
        _set_outdoor(hass, 0.0)
        await _run_hours(hass, at_start, 1, 20.0, 50.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    return entry


async def test_reset_action_requires_confirm_true(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 25.0, 92.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 2, 25.0, 92.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    index_id = _eid(hass, entry, "sensor", "mold_index")
    assert float(hass.states.get(index_id).state) > 0.0
    device_id = _device(hass, entry)
    for data in ({"device_id": device_id}, {"device_id": device_id, "confirm": False}):
        with pytest.raises(vol.Invalid):
            await hass.services.async_call(DOMAIN, "reset_index", data, blocking=True)
    assert float(hass.states.get(index_id).state) > 0.0
    await hass.services.async_call(DOMAIN, "reset_index", {"device_id": device_id, "confirm": True}, blocking=True)
    assert float(hass.states.get(index_id).state) == 0.0


async def test_actions_reject_the_site_device(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    site = get_device(dr.async_get(hass), entry.entry_id, entry.entry_id)
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(DOMAIN, "reset_index", {"device_id": site.id, "confirm": True}, blocking=True)
    assert err.value.translation_key == "not_a_space"


async def test_recompute_returns_before_and_after(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 25.0, 92.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 3, 25.0, 92.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    resp = await hass.services.async_call(
        DOMAIN,
        "recompute_from_history",
        {"device_id": _device(hass, entry), "confirm": True},
        blocking=True,
        return_response=True,
    )
    assert resp["hours_replayed"] >= 3
    assert set(resp["before"]) == {"L", "E", "C"}
    assert resp["after"]["L"] == pytest.approx(resp["before"]["L"], abs=1e-3)  # rounded ring inputs
    index = float(hass.states.get(_eid(hass, entry, "sensor", "mold_index")).state)
    assert index == pytest.approx(resp["after"]["E"])


async def test_record_surface_reading(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    entry = await _exterior_room(hass, at_start)
    device_id = _device(hass, entry)
    resp = await hass.services.async_call(
        DOMAIN,
        "record_surface_reading",
        {
            "device_id": device_id,
            "temperature": 59.0,
            "unit": "fahrenheit",
            "time": START.isoformat(),
            "source": "contact",
        },
        blocking=True,
        return_response=True,
    )
    assert resp["qualified"] is True and resp["qualifying_count"] == 1
    assert resp["calibrated_factor"] is None  # one reading is a spot check only
    assert resp["surface_humidity_low"] < resp["surface_humidity"] < resp["surface_humidity_high"]
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN,
            "record_surface_reading",
            {
                "device_id": device_id,
                "temperature": 15.0,
                "unit": "celsius",
                "source": "contact",
                "time": "2030-01-01T00:00:00+00:00",
            },
            blocking=True,
            return_response=True,
        )
    assert err.value.translation_key == "time_outside_history"
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN,
            "record_surface_reading",
            {"device_id": device_id, "temperature": 500.0, "unit": "celsius", "source": "infrared"},
            blocking=True,
            return_response=True,
        )
    assert err.value.translation_key == "reading_out_of_range"


async def test_diagnostics_reveal_no_names_ids_or_series(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    entry = await _exterior_room(hass, at_start, hours=3)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = json.dumps(diag)
    for name in ("Site", "Space A", T_AIR, RH_AIR, T_OUT, "mw_test"):
        assert name not in text
    assert not [m for m in ENTITY_ID.findall(text) if m.startswith(("sensor.", "weather.", "binary_sensor."))]

    def longest(node: Any) -> int:
        if isinstance(node, dict):
            return max((longest(v) for v in node.values()), default=0)
        if isinstance(node, list):
            here = len(node) if all(isinstance(v, (int, float)) for v in node) else 0
            return max([here, *(longest(v) for v in node)])
        return 0

    assert longest(diag) <= c.DIAG_MAX_LIST_LEN.value
    assert "hourly" not in diag["spaces"][0]  # detailed export is opt-in


async def test_missing_entity_issue_after_grace_and_picker_fix(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    assert await async_setup_component(hass, "repairs", {})
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    sub = next(iter(entry.subentries.values()))
    issue_id = f"invalid_unit_{sub.subentry_id}_air_rh"
    hass.states.async_set(RH_AIR, "55.0", {"unit_of_measurement": "g/m³"})
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None  # grace period
    for _ in range(c.STALE_SENSOR_S.value // c.HEARTBEAT_S.value + 1):
        await _tick(hass, at_start, c.HEARTBEAT_S.value)
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is not None
    replacement = "sensor.mw_test_air_humidity_2"
    hass.states.async_set(replacement, "50.0", {"unit_of_measurement": PERCENTAGE})
    manager = repairs_flow_manager(hass)
    flow = await manager.async_init(DOMAIN, data={"issue_id": issue_id})
    assert flow["step_id"] == "pick"
    result = await manager.async_configure(flow["flow_id"], {"entity": replacement})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.subentries[sub.subentry_id].data["air_humidity"] == replacement
