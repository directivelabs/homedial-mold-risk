"""Inputs, freshness and range handling in the glue (spec HA §7.12, §7.13; Test T4 H-6 to H-12,
H-24, H-29, H-31 to H-33). Entity IDs use the ``mw_test_`` prefix; values are generic."""

from __future__ import annotations

from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import PERCENTAGE, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.dlabs_hygrisk.core import const as c

from .conftest import RH_AIR, T_AIR, T_OUT, T_PROBE, WEATHER
from .test_entities import START, _eid, _run_hours, _set_air, _setup, _space, _tick

HALF_HOUR = c.HOUR_S.value / 2
MEASUREMENTS = ("mold_index", "index_room_air", "surface_temperature", "surface_humidity", "dew_point")


@pytest.fixture
def at_start(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(START)
    return freezer


def _state(hass: HomeAssistant, entry, platform: str, key: str, title: str = "Space A"):
    return hass.states.get(_eid(hass, entry, platform, key, title))


def _set(hass: HomeAssistant, entity_id: str, value: Any, unit: str | None, **attrs: Any) -> None:
    hass.states.async_set(entity_id, str(value), {"unit_of_measurement": unit, **attrs} if unit else attrs)


async def _run_half_hours(hass: HomeAssistant, freezer: FrozenDateTimeFactory, n: int, fn) -> None:
    """Call ``fn(i)`` then advance 30 minutes, n times (the heartbeat closes due hours)."""
    for i in range(n):
        fn(i)
        await _tick(hass, freezer, HALF_HOUR)


# --- H-6 / H-7 bad inputs ------------------------------------------------------------------------


@pytest.mark.parametrize("bad", ["unknown", "unavailable", "nan", "abc", "95.0"])
async def test_bad_air_value_is_invalid_never_zero(hass: HomeAssistant, at_start: FrozenDateTimeFactory, bad) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    _set(hass, T_AIR, bad, "°C")  # 95 °C is outside the air plausibility range (canonical §E)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    assert _state(hass, entry, "sensor", "mold_risk").state == STATE_UNAVAILABLE
    for key in MEASUREMENTS:
        assert _state(hass, entry, "sensor", key).state == STATE_UNAVAILABLE, key
    problem = _state(hass, entry, "binary_sensor", "data_problem")
    assert problem.state == "on"
    assert problem.attributes["inputs"] == ["air_t"] and problem.attributes["codes"] == ["input_invalid"]


async def test_stale_air_input(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _tick(hass, at_start, c.STALE_SENSOR_S.value + c.HEARTBEAT_S.value)  # no report at all
    problem = _state(hass, entry, "binary_sensor", "data_problem")
    assert problem.state == "on" and problem.attributes["codes"] == ["input_stale"]
    assert sorted(problem.attributes["inputs"]) == ["air_rh", "air_t"]
    assert _state(hass, entry, "sensor", "mold_risk").state == STATE_UNAVAILABLE
    assert _state(hass, entry, "sensor", "advice").state == "fix_air_sensor"


async def test_frozen_air_pair(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """Both T and RH re-report the same value for more than the frozen limit: INPUT_FROZEN."""
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    n = int(c.FROZEN_LIMIT_S.value // HALF_HOUR) + 3
    await _run_half_hours(hass, at_start, n, lambda i: _set_air(hass, 21.0, 55.0))
    problem = _state(hass, entry, "binary_sensor", "data_problem")
    assert problem.state == "on" and problem.attributes["codes"] == ["input_frozen"]
    assert _state(hass, entry, "sensor", "mold_risk").state == STATE_UNAVAILABLE
    # One value changes: the joint rule clears at once.
    _set_air(hass, 21.5, 55.0)
    await hass.async_block_till_done()  # deliver the state event before the next heartbeat
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    assert _state(hass, entry, "binary_sensor", "data_problem").state == "off"


async def test_same_value_reports_keep_a_sensor_fresh(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """H-8: a sensor re-reporting the same value every 50 minutes stays fresh (last_reported)."""
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    for i in range(6):
        _set(hass, T_AIR, 21.0 + 0.1 * (i % 2), "°C")  # T changes, so the pair is not frozen
        _set(hass, RH_AIR, 55.0, PERCENTAGE)  # RH re-reports the same value
        await _tick(hass, at_start, 50 * c.HEARTBEAT_S.value)
    assert _state(hass, entry, "binary_sensor", "data_problem").state == "off"
    assert _state(hass, entry, "sensor", "mold_risk").state != STATE_UNAVAILABLE


async def test_slow_reporting_sensor_and_raised_stale_limit(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    """H-24: a 3.5 h reporting interval is stale under the 2 h default; raising the limit to
    5 h makes it valid and raises PARAMS_CHANGED (the stale limit is a param_hash member)."""
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    await _tick(hass, at_start, 3.5 * c.HOUR_S.value)
    assert _state(hass, entry, "binary_sensor", "data_problem").attributes["codes"] == ["input_stale"]
    sub = next(iter(entry.subentries.values()))
    hass.config_entries.async_update_subentry(
        entry, sub, data={**sub.data, "stale_sensor_override": 5 * c.HOUR_S.value}
    )
    await hass.async_block_till_done()
    for i in range(3):
        _set_air(hass, 21.0 + 0.1 * (i % 2), 55.0)
        for _ in range(7):
            await _tick(hass, at_start, HALF_HOUR)
    limited = _state(hass, entry, "binary_sensor", "result_limited")
    assert "params_changed" in limited.attributes["flags"]
    assert "input_stale" not in limited.attributes["flags"]
    assert _state(hass, entry, "sensor", "mold_risk").state != STATE_UNAVAILABLE


# --- H-9 / H-10 units, unit-system switch, elevation -------------------------------------------


async def test_unit_system_switch_keeps_delta_unit_and_rewrites_attributes(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory
) -> None:
    """O-14 adopted: a difference keeps its registered unit and value across a unit-system
    change (native °C, TEMPERATURE_DELTA; no statistics unit change, O-39). Absolute
    temperature attributes still follow the new unit."""
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    margin_c = float(_state(hass, entry, "sensor", "dew_point_margin").state)
    await hass.config.async_update(unit_system="us_customary")
    await hass.async_block_till_done()
    assert hass.config.units is US_CUSTOMARY_SYSTEM
    margin = _state(hass, entry, "sensor", "dew_point_margin")
    assert margin.attributes["unit_of_measurement"] == UnitOfTemperature.CELSIUS
    assert float(margin.state) == pytest.approx(margin_c, abs=1e-12)
    assert _state(hass, entry, "sensor", "dew_point").attributes["unit"] == UnitOfTemperature.FAHRENHEIT


async def test_elevation_changes_nothing(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 21.0, 75.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 75.0)
    before = {k: _state(hass, entry, "sensor", k).state for k in MEASUREMENTS}
    await hass.config.async_update(elevation=2500)
    await hass.async_block_till_done()
    assert {k: _state(hass, entry, "sensor", k).state for k in MEASUREMENTS} == before


# --- H-11 weather source ----------------------------------------------------------------------


async def test_weather_source(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    def weather(temp: float, wind: float) -> None:
        hass.states.async_set(
            WEATHER,
            "cloudy",
            {"temperature": temp, "temperature_unit": UnitOfTemperature.FAHRENHEIT, "wind_speed": wind},
        )

    weather(23.0, 1.0)  # -5 °C in its own unit
    _set_air(hass, 20.0, 50.0)
    entry = await _setup(
        hass, _space("Space A", exterior_surface="yes", spot_preset="open_exterior_wall"), outdoor_temperature=WEATHER
    )
    for i in range(2):
        weather(23.0 + (i % 2) * 0.18, float(i))
        await _run_hours(hass, at_start, 1, 20.0, 50.0)
    status = hass.states.get(_eid_site(hass, entry, "outdoor_status"))
    assert status.state == "ok" and status.attributes["source_kind"] == "weather"
    surface = float(_state(hass, entry, "sensor", "surface_temperature").state)
    assert surface == pytest.approx(-5.0 + c.DESIGN_PRESET_OPEN_WALL_F.value * 25.0, abs=0.2)
    limited = _state(hass, entry, "binary_sensor", "result_limited")
    assert "outdoor_weather_service" in limited.attributes["flags"]
    # The temperature stops changing while other attributes keep updating: frozen after the limit.
    n = int(c.FROZEN_LIMIT_S.value // HALF_HOUR) + 3
    await _run_half_hours(
        hass, at_start, n, lambda i: (weather(23.0, float(i)), _set_air(hass, 20.0 + 0.1 * (i % 2), 50.0))
    )
    problem = _state(hass, entry, "binary_sensor", "data_problem")
    assert problem.state == "on" and "outdoor_t" in problem.attributes["inputs"]
    assert "input_frozen" in problem.attributes["codes"]
    assert hass.states.get(_eid_site(hass, entry, "outdoor_status")).state == "frozen"


def _eid_site(hass: HomeAssistant, entry, key: str) -> str:
    from homeassistant.helpers import entity_registry as er

    from custom_components.dlabs_hygrisk.const import DOMAIN

    eid = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
    assert eid is not None
    return eid


# --- H-12 hour close with quiet sensors -------------------------------------------------------


async def test_hour_closes_within_one_heartbeat(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _tick(hass, at_start, c.HOUR_S.value - c.HEARTBEAT_S.value)
    assert _state(hass, entry, "sensor", "mold_risk").state == STATE_UNAVAILABLE  # hour still open
    await _tick(hass, at_start, 2 * c.HEARTBEAT_S.value)
    assert _state(hass, entry, "sensor", "mold_risk").state == "low"


# --- H-29 configuration reads are never stale -------------------------------------------------


async def test_configuration_is_never_freshness_checked(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 15.0, 60.0)
    entry = await _setup(hass, _space("Space A", space_type="below_grade"), ground_reference=10.0)
    await _run_hours(hass, at_start, 3, 15.0, 60.0)
    limited = _state(hass, entry, "binary_sensor", "result_limited")
    assert "ground_ref_missing" not in limited.attributes["flags"]
    assert "input_stale" not in limited.attributes["flags"]
    ground = hass.states.get(_eid_site(hass, entry, "ground_reference"))
    assert float(ground.state) == 10.0 and ground.attributes["source"] == "entered"


# --- H-31 range handling in the glue ----------------------------------------------------------


async def test_cold_outdoor_is_valid_and_surface_declines(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """(a) Outdoor -50 °C, room 20 °C, preset f 0.70: Ts = -1.0 °C, a valid decline hour (V25)."""
    _set(hass, T_OUT, -50.0, "°C")
    _set_air(hass, 20.0, 50.0)
    entry = await _setup(
        hass, _space("Space A", exterior_surface="yes", spot_preset="open_exterior_wall"), outdoor_temperature=T_OUT
    )
    for _ in range(2):
        _set(hass, T_OUT, -50.0 + 0.01 * _, "°C")
        await _run_hours(hass, at_start, 1, 20.0, 50.0)
    assert float(_state(hass, entry, "sensor", "surface_temperature").state) == pytest.approx(-1.0, abs=0.01)
    limited = _state(hass, entry, "binary_sensor", "result_limited")
    assert "below_freezing" in limited.attributes["flags"]
    assert _state(hass, entry, "binary_sensor", "data_problem").state == "off"


async def test_hot_attic_air_is_a_held_hour(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """(b) Attic air 65 °C: valid, held; Td and RHs unknown this hour; data_problem off."""
    _set(hass, T_OUT, 30.0, "°C")
    _set_air(hass, 65.0, 10.0)
    entry = await _setup(hass, _space("Space A", space_type="attic", attic_type="vented"), outdoor_temperature=T_OUT)
    for i in range(2):
        _set(hass, T_OUT, 30.0 + 0.1 * i, "°C")
        await _run_hours(hass, at_start, 1, 65.0, 10.0)
    assert _state(hass, entry, "sensor", "dew_point").state == STATE_UNKNOWN
    assert _state(hass, entry, "sensor", "mold_risk").state != STATE_UNAVAILABLE
    assert "out_of_range_air" in _state(hass, entry, "binary_sensor", "result_limited").attributes["flags"]
    assert _state(hass, entry, "binary_sensor", "data_problem").state == "off"


async def test_implausible_outdoor_is_invalid(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """(d) Outdoor 61 °C is outside the outdoor plausibility range: INPUT_INVALID, data_problem on."""
    _set(hass, T_OUT, 61.0, "°C")
    _set_air(hass, 20.0, 50.0)
    entry = await _setup(
        hass, _space("Space A", exterior_surface="yes", spot_preset="open_exterior_wall"), outdoor_temperature=T_OUT
    )
    await _run_hours(hass, at_start, 1, 20.0, 50.0)
    problem = _state(hass, entry, "binary_sensor", "data_problem")
    assert problem.state == "on" and problem.attributes["inputs"] == ["outdoor_t"]
    assert _state(hass, entry, "sensor", "mold_risk").state == "uncertain"  # never low (V-7)


# --- H-32 steady probe -------------------------------------------------------------------------


async def test_steady_probe_is_not_frozen(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """A slab probe steady for 48 h while the air moves less than 1 K and To is absent."""
    _set(hass, T_PROBE, 288.15, UnitOfTemperature.KELVIN)
    _set_air(hass, 18.0, 55.0)
    entry = await _setup(hass, _space("Space A", space_type="below_grade", probe=T_PROBE), ground_reference=10.0)
    n = int(2 * c.FROZEN_LIMIT_S.value // HALF_HOUR)

    def report(i: int) -> None:
        _set(hass, T_PROBE, 288.15, UnitOfTemperature.KELVIN)  # same value, re-reported
        _set_air(hass, 18.0 + 0.2 * (i % 2), 55.0)

    await _run_half_hours(hass, at_start, n, report)
    assert _state(hass, entry, "sensor", "surface_method").state == "measured"
    assert "input_frozen" not in _state(hass, entry, "binary_sensor", "result_limited").attributes["flags"]


# --- H-33 critical surface temperature with no root --------------------------------------------


async def test_critical_temperature_without_root(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    _set_air(hass, 20.0, 20.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 20.0, 20.0)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    crit = _state(hass, entry, "sensor", "critical_surface_temperature")
    assert crit.state == STATE_UNKNOWN and crit.attributes["reason"] == "no_growth_temperature"
