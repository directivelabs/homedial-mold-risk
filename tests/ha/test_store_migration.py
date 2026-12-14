"""Store load, round trip, unreadable Store and removal (spec HA §7.15; canonical §H; Test T4
H-14, H-18, H-23).

``tests/fixtures/store_v1.json`` is a committed schema-1 Store built with the pure core from
generic values (an interior room at 25 °C / 92 % for 30 hours before the test start). ``<ENTRY>``
and ``<SPACE>`` are replaced with the test's entry and subentry IDs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.repairs import repairs_flow_manager
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dlabs_hygrisk.const import DOMAIN
from custom_components.dlabs_hygrisk.core import const as c

from .test_entities import START, _eid, _run_hours, _set_air, _setup, _space, _tick

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "store_v1.json"


@pytest.fixture
def at_start(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(START)
    return freezer


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Site",
        data={"name": "Site", "outdoor_temperature": None, "outdoor_humidity": None},
        subentries_data=[_space("Space A")],
    )
    entry.add_to_hass(hass)
    return entry


def _fixture_for(entry: MockConfigEntry) -> dict[str, Any]:
    sid = next(iter(entry.subentries))
    raw = FIXTURE.read_text(encoding="utf-8").replace("<ENTRY>", entry.entry_id).replace("<SPACE>", sid)
    return json.loads(raw)


async def test_v1_fixture_loads_with_m_and_timers(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory, hass_storage: dict[str, Any]
) -> None:
    """H-18 (a): a committed schema-1 Store loads; M and timers are kept; the index-type
    entities show the stored values at once (no RestoreSensor)."""
    _set_air(hass, 25.0, 92.0)
    entry = _entry(hass)
    stored = _fixture_for(entry)
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = stored
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    space = next(iter(stored["data"]["spaces"].values()))
    rt = next(iter(entry.runtime_data.coordinator.spaces.values()))
    for key in ("L", "E", "C"):
        assert rt.state.series[key] == space["series"][key]
    assert rt.state.last_processed_hour == space["last_processed_hour"]
    index = hass.states.get(_eid(hass, entry, "sensor", "mold_index"))
    assert float(index.state) == pytest.approx(space["series"]["E"]["m"], abs=1e-12)
    assert hass.states.get(_eid(hass, entry, "sensor", "surface_temperature")).state == STATE_UNAVAILABLE


async def test_round_trip_keeps_every_field(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory, hass_storage: dict[str, Any]
) -> None:
    """H-14: one Store per site entry, per-space sections keyed by subentry ID; every listed
    per-space and per-site field round-trips unchanged through an unload and a reload."""
    _set_air(hass, 25.0, 92.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 3, 25.0, 92.0)
    await _tick(hass, at_start, c.HOUR_S.value / 3)  # mid-hour: a non-empty accumulator
    key = f"{DOMAIN}.{entry.entry_id}"
    assert await hass.config_entries.async_unload(entry.entry_id)
    saved = json.loads(json.dumps(hass_storage[key]["data"]))
    assert list(saved["spaces"]) == list(entry.subentries)
    space = next(iter(saved["spaces"].values()))
    for field in (
        "schema_version",
        "model_version",
        "param_hash",
        "first_hour",
        "last_processed_hour",
        "series",
        "accumulator",
        "ring",
        "calibration_samples",
        "calibrated_f_record",
        "spot_readings",
        "gap_log",
        "input_trackers",
        "flag_state",
    ):
        assert field in space, field
    for field in ("daily", "to_ring", "tg_learned", "tg_days", "valid_days_in_window", "input_trackers"):
        assert field in saved["site"], field
    assert space["accumulator"]["cov"] > 0
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coord = entry.runtime_data.coordinator
    rt = next(iter(coord.spaces.values()))
    reloaded = json.loads(rt.state.to_json())
    for field in ("series", "ring", "first_hour", "last_processed_hour", "gap_log", "calibrated_f_record"):
        assert reloaded[field] == space[field], field
    acc = rt.air.to_dict()
    # Without a recorder a reload is a stop: the held values are cut, the open hour is kept.
    assert acc["last"] == {"T": None, "RH": None}
    assert {k: v for k, v in acc.items() if k != "last"} == {
        k: v for k, v in space["accumulator"].items() if k != "last"
    }


async def test_corrupt_store_is_kept_and_fix_starts_from_zero(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory, hass_storage: dict[str, Any]
) -> None:
    """H-18 (b): HA renames a corrupt file and returns nothing (O-48). The coordinator sees
    that a file existed, never writes, and asks in Repairs. On confirm: M = 0, first_hour =
    now, HISTORY_SHORT and HISTORY_BROKEN set."""
    assert await async_setup_component(hass, "repairs", {})
    _set_air(hass, 25.0, 92.0)
    entry = _entry(hass)
    key = f"{DOMAIN}.{entry.entry_id}"
    with patch("custom_components.dlabs_hygrisk.coordinator.os.path.exists", return_value=True):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    issue_id = f"store_unreadable_{entry.entry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id).translation_key == "store_unreadable"
    await _run_hours(hass, at_start, 1, 25.0, 92.0)
    assert key not in hass_storage  # never written
    assert hass.states.get(_eid(hass, entry, "sensor", "mold_index")).state == STATE_UNAVAILABLE
    manager = repairs_flow_manager(hass)
    flow = await manager.async_init(DOMAIN, data={"issue_id": issue_id})
    result = await manager.async_configure(flow["flow_id"], {})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None
    assert key in hass_storage
    await _run_hours(hass, at_start, 1, 25.0, 92.0)
    flags = hass.states.get(_eid(hass, entry, "binary_sensor", "result_limited")).attributes["flags"]
    assert {"history_short", "history_broken"} <= set(flags)


async def test_store_removed_only_with_the_entry(
    hass: HomeAssistant, at_start: FrozenDateTimeFactory, hass_storage: dict[str, Any]
) -> None:
    """H-23: unload keeps the Store; removing the entry removes it."""
    _set_air(hass, 21.0, 55.0)
    entry = await _setup(hass, _space("Space A"))
    await _run_hours(hass, at_start, 1, 21.0, 55.0)
    key = f"{DOMAIN}.{entry.entry_id}"
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert key in hass_storage
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage
