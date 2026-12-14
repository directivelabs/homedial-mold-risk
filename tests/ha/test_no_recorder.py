"""Without a recorder, missed hours stay paused (spec HA §7.15 step 4; D-11)."""

from __future__ import annotations

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from custom_components.dlabs_hygrisk.core import const as c

from .test_entities import START, _eid, _set_air, _tick
from .test_restart_backfill import _entry, _run


@pytest.fixture
def at_start(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(START)
    return freezer


async def test_without_backfill_missed_hours_stay_paused(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """No recorder: the unloaded hours are paused, so B falls behind A (never invented)."""
    phase = [0]
    _set_air(hass, 24.0, 90.0)
    a = await _entry(hass, "Site A")
    b = await _entry(hass, "Site B")
    await _run(hass, at_start, 1, phase)
    assert await hass.config_entries.async_unload(b.entry_id)
    await _run(hass, at_start, 3, phase)
    assert await hass.config_entries.async_setup(b.entry_id)
    await hass.async_block_till_done()
    await _run(hass, at_start, 1, phase)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    m_a = float(hass.states.get(_eid(hass, a, "sensor", "mold_index")).state)
    m_b = float(hass.states.get(_eid(hass, b, "sensor", "mold_index")).state)
    assert 0.0 < m_b < m_a
    paused = b.runtime_data.coordinator.spaces[next(iter(b.subentries))].state.get_series("L").paused_hours
    assert paused >= 2
