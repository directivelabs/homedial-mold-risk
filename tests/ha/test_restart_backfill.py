"""Recorder backfill and statistics warm-up (spec HA §7.15; canonical §H; Test T4 H-15, H-17).

Backfill equals live on unambiguous hours: entry A stays loaded; entry B, on the same
sensors, is unloaded for several hours and then replays them from the recorder.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from custom_components.dlabs_hygrisk.const import DOMAIN
from custom_components.dlabs_hygrisk.core import const as c

from .test_entities import START, _eid, _set_air, _space, _tick


async def _entry(hass: HomeAssistant, title: str, **options: Any) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={"name": title, "outdoor_temperature": None, "outdoor_humidity": None},
        options=options,
        subentries_data=[_space("Space A")],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _run(hass: HomeAssistant, freezer: FrozenDateTimeFactory, hours: int, phase: list[int]) -> None:
    """Change T and RH every 20 minutes (so every row is a value change) and tick."""
    steps = c.HOUR_S.value // (c.HEARTBEAT_S.value * 20)
    for _ in range(hours * steps):
        phase[0] += 1
        k = phase[0] % 3
        _set_air(hass, 24.0 + 0.5 * k, 90.0 + k)
        for _ in range(20):
            await _tick(hass, freezer, c.HEARTBEAT_S.value)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(recorder_mock: Any, enable_custom_integrations: Any) -> None:
    """The recorder must be set up before hass (overrides the conftest fixture here)."""
    return


@pytest.fixture
def at_start(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(START)
    return freezer


async def test_backfill_equals_live_after_unloaded_hours(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    phase = [0]
    _set_air(hass, 24.0, 90.0)
    a = await _entry(hass, "Site A")
    b = await _entry(hass, "Site B")
    await _run(hass, at_start, 2, phase)
    assert await hass.config_entries.async_unload(b.entry_id)
    await _run(hass, at_start, 3, phase)
    await async_wait_recording_done(hass)
    assert await hass.config_entries.async_setup(b.entry_id)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    await hass.async_block_till_done()
    await _run(hass, at_start, 1, phase)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    m_a = float(hass.states.get(_eid(hass, a, "sensor", "mold_index")).state)
    m_b = float(hass.states.get(_eid(hass, b, "sensor", "mold_index")).state)
    assert m_a > 0.0
    assert m_b == pytest.approx(m_a, abs=1e-9)
    report = b.runtime_data.coordinator.backfill_report
    assert report is not None and report.rows > 0 and report.ambiguous_hours == 0


async def test_warmup_from_statistics_is_approximate(hass: HomeAssistant, at_start: FrozenDateTimeFactory) -> None:
    """Opt-in warm-up: hourly statistics before first setup become approximate hours."""
    from homeassistant.components.recorder.models import StatisticMeanType
    from homeassistant.components.recorder.statistics import async_import_statistics

    from .conftest import RH_AIR, T_AIR

    hours = 5
    first = START - timedelta(hours=hours)
    for entity_id, unit, mean in ((T_AIR, "°F", 77.0), (RH_AIR, "%", 92.0)):
        meta = {
            "source": "recorder",
            "statistic_id": entity_id,
            "unit_of_measurement": unit,
            "has_mean": True,
            "mean_type": StatisticMeanType.ARITHMETIC,
            "has_sum": False,
            "name": None,
            "unit_class": None,
        }
        rows = [{"start": first + timedelta(hours=i), "mean": mean, "min": mean, "max": mean} for i in range(hours)]
        async_import_statistics(hass, meta, rows)
    await async_wait_recording_done(hass)
    _set_air(hass, 25.0, 92.0)
    entry = await _entry(hass, "Site", warmup_from_statistics=True)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    st = entry.runtime_data.coordinator.spaces[next(iter(entry.subentries))].state
    assert st.get_series("L").approximate_hours == hours
    assert st.get_series("L").m > 0.0
    assert any(r["approx_bit"] for r in st.ring)
    await _tick(hass, at_start, c.HEARTBEAT_S.value)
    limited = hass.states.get(_eid(hass, entry, "binary_sensor", "result_limited"))
    assert "history_approximate" in limited.attributes["flags"]
