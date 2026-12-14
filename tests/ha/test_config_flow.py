"""Config flow tests (spec HA §7.5-§7.8, §7.25 config flow; Test H-2, H-36)."""

from __future__ import annotations

from pathlib import Path

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dlabs_hygrisk.const import DOMAIN, SUBENTRY_SPACE
from custom_components.dlabs_hygrisk.core import const as c

from .conftest import BAD_UNIT, RH_AIR, RH_OUT, T_AIR, T_OUT, T_PROBE, WEATHER

pytestmark = pytest.mark.usefixtures("sensors")
INTEGRATION = Path(__file__).resolve().parents[2] / "custom_components" / "dlabs_hygrisk"


async def _site(hass: HomeAssistant, **data) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Site", data={"name": "Site", "outdoor_temperature": T_OUT, **data})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


# --- Site flow -------------------------------------------------------------------------------------


async def test_site_flow_with_outdoor_and_ground_reference(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    assert set(result["description_placeholders"]) == {"readme_url", "terms_url"}  # no URLs in strings
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Site",
            "outdoor_temperature": T_OUT,
            "outdoor_humidity": RH_OUT,
            "ground_reference": 50.0,
            "ground_reference_unit": "fahrenheit",
            "tolerance_rh": 5.0,
            "tolerance_t": 0.6,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    data = result["data"]
    assert data["ground_reference"] == pytest.approx(10.0)  # °F entry stored in °C
    assert data["tolerance_t"] == pytest.approx(0.6)
    assert data["outdoor_humidity"] == RH_OUT


async def test_site_flow_without_outdoor_source(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Site"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["outdoor_temperature"] is None and result["data"]["ground_reference"] is None


async def test_site_flow_weather_source_accepted(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Site", "outdoor_temperature": WEATHER}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("fields", "error_field", "error"),
    [
        ({"outdoor_temperature": BAD_UNIT}, "outdoor_temperature", "invalid_temperature_source"),
        ({"outdoor_humidity": T_AIR}, "outdoor_humidity", "invalid_humidity_source"),
        (
            {"ground_reference": 70.0, "ground_reference_unit": "celsius"},
            "ground_reference",
            "ground_reference_out_of_range",
        ),
        ({"name": "x" * (c.NAME_LENGTH.value[1] + 1)}, "name", "name_length"),
    ],
)
async def test_site_flow_errors(hass: HomeAssistant, fields, error_field, error) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Site", **fields})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {error_field: error}


async def test_us_customary_tolerance_shown_and_stored_as_difference(hass: HomeAssistant) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    default = next(k.default() for k in result["data_schema"].schema if k == "tolerance_t")
    assert default == pytest.approx(1.08)  # 0.6 K × 1.8, no offset
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Site", "tolerance_t": 1.8})
    assert result["data"]["tolerance_t"] == pytest.approx(1.0)


async def test_site_reconfigure_updates_and_reloads(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"outdoor_temperature": WEATHER, "ground_reference": 12.0, "ground_reference_unit": "celsius"},
    )
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert entry.data["outdoor_temperature"] == WEATHER and entry.data["ground_reference"] == 12.0


# --- Options --------------------------------------------------------------------------------------


async def test_options_flow_saves_internal_units(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "stale_sensor": 3.0,
            "stale_outdoor": 4.0,
            "frozen_limit": 48.0,
            "probe_frozen_movement": 2.0,
            "warmup_from_statistics": True,
            "agency_reference": "us_epa",
            "detailed_diagnostics": False,
            "tolerance_rh": 4.0,
            "tolerance_t": 0.5,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["stale_sensor"] == 3 * c.HOUR_S.value
    assert entry.options["frozen_limit"] == 48 * c.HOUR_S.value
    assert entry.options["probe_frozen_movement"] == 2.0


# --- Space subentry flow ----------------------------------------------------------------------------


async def _start_space(hass: HomeAssistant, entry: MockConfigEntry, space_type: str, name: str = "Space A"):
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_SPACE), context={"source": SOURCE_USER}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"space_type": space_type})
    assert result["step_id"] == "sensors"
    return await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": name, "air_temperature": T_AIR, "air_humidity": RH_AIR}
    )


def _fields(result) -> set[str]:
    return {str(k) for k in result["data_schema"].schema} if result.get("data_schema") else set()


async def _finish(hass, result, details=None, surface=None, material=None):
    if result["step_id"] == "details":
        result = await hass.config_entries.subentries.async_configure(result["flow_id"], details or {})
    assert result["step_id"] == "surface"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], surface or {})
    assert result["step_id"] == "material"
    return await hass.config_entries.subentries.async_configure(result["flow_id"], material or {})


@pytest.mark.parametrize("space_type", ["room", "bathroom", "below_grade", "crawl_space", "attic", "garage"])
async def test_every_space_type_can_be_added(hass: HomeAssistant, space_type: str) -> None:
    entry = await _site(hass)
    result = await _start_space(hass, entry, space_type)
    details = {"ground_contact": "none"} if space_type in ("room", "bathroom") else {}
    if space_type == "garage":
        assert result["step_id"] == "surface"  # no details for a garage
    result = await _finish(hass, result, details=details)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    sub = next(iter(entry.subentries.values()))
    expected = "very_sensitive" if space_type in ("crawl_space", "attic") else "sensitive"
    assert sub.data["material_class"] == expected and sub.data["space_type"] == space_type
    assert sub.title == "Space A"


async def test_ground_contact_required_without_default(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    result = await _start_space(hass, entry, "room")
    key = next(k for k in result["data_schema"].schema if k == "ground_contact")
    assert key.default is __import__("voluptuous").UNDEFINED and str(type(key).__name__) == "Required"
    with pytest.raises(Exception):  # noqa: B017  # missing required field
        await hass.config_entries.subentries.async_configure(result["flow_id"], {"exterior_surface": "yes"})


@pytest.mark.parametrize(
    ("details", "spot_offered"),
    [
        ({"exterior_surface": "yes", "ground_contact": "none"}, True),
        ({"exterior_surface": "not_sure", "ground_contact": "none"}, True),
        ({"exterior_surface": "no", "ground_contact": "none"}, False),
        ({"exterior_surface": "yes", "ground_contact": "slab"}, False),  # ground-coupled: probe only (H-36)
        ({"exterior_surface": "yes", "ground_contact": "not_sure"}, False),
    ],
)
async def test_spot_preset_only_for_exterior_surface_rooms(hass: HomeAssistant, details, spot_offered) -> None:
    entry = await _site(hass)
    result = await _start_space(hass, entry, "room")
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], details)
    assert result["step_id"] == "surface"
    assert ("spot_preset" in _fields(result)) is spot_offered
    assert {"probe", "duct_probe", "wood_mc", "equipment_entity", "near_equipment"} <= _fields(result)
    assert "reference_space" not in _fields(result)  # rooms have no reference room


async def test_crawl_room_above_and_bathroom_reference(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    await _finish(hass, await _start_space(hass, entry, "room", "Room A"), details={"ground_contact": "none"})
    room_id = next(iter(entry.subentries))
    result = await _start_space(hass, entry, "crawl_space", "Crawl A")
    assert {"crawl_type", "room_above"} <= _fields(result) and "joist_offset" not in _fields(result)
    result = await _finish(hass, result, details={"crawl_type": "hybrid", "room_above": room_id})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    crawl = next(s for s in entry.subentries.values() if s.title == "Crawl A")
    assert crawl.data["room_above"] == room_id and crawl.data["crawl_type"] == "hybrid"
    result = await _start_space(hass, entry, "bathroom", "Bath A")
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"ground_contact": "none"})
    assert "reference_space" in _fields(result)


async def test_space_errors(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    await _finish(hass, await _start_space(hass, entry, "garage", "Dup"))
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_SPACE), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"space_type": "attic"})
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "dup", "air_temperature": BAD_UNIT, "air_humidity": T_AIR}
    )
    assert result["errors"] == {
        "name": "name_in_use",
        "air_temperature": "invalid_temperature_source",
        "air_humidity": "invalid_humidity_source",
    }
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Attic", "air_temperature": T_AIR, "air_humidity": RH_AIR}
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"probe": BAD_UNIT})
    assert result["errors"] == {"probe": "invalid_temperature_source"}
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {"probe": T_PROBE})
    assert result["step_id"] == "material"


# --- Space reconfigure (HA §7.8) -------------------------------------------------------------------


async def _space(hass, entry, space_type="room", details=None):
    await _finish(hass, await _start_space(hass, entry, space_type), details=details)
    return next(iter(entry.subentries.values()))


async def _reconfigure(hass, entry, sub, step):
    result = await entry.start_subentry_reconfigure_flow(hass, sub.subentry_id)
    assert result["type"] is FlowResultType.MENU
    return result, await hass.config_entries.subentries.async_configure(result["flow_id"], {"next_step_id": step})


async def test_reconfigure_menu_depends_on_space(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    room = await _space(hass, entry, details={"exterior_surface": "yes", "ground_contact": "none"})
    result = await entry.start_subentry_reconfigure_flow(hass, room.subentry_id)
    assert "calibration" in result["menu_options"] and "band_scheme" not in result["menu_options"]
    slab_entry = await _site(hass)
    slab = await _space(hass, slab_entry, details={"exterior_surface": "yes", "ground_contact": "slab"})
    result = await slab_entry.start_subentry_reconfigure_flow(hass, slab.subentry_id)
    assert "calibration" not in result["menu_options"]  # never for ground-coupled rooms (D-05)


async def test_reconfigure_sensors_renames(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    sub = await _space(hass, entry, details={"ground_contact": "none"})
    _, result = await _reconfigure(hass, entry, sub, "sensors")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Renamed", "air_temperature": T_AIR, "air_humidity": RH_AIR}
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.subentries[sub.subentry_id].title == "Renamed"


async def test_reconfigure_crawl_joist_offset_in_display_units(hass: HomeAssistant) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    entry = await _site(hass)
    sub = await _space(hass, entry, "crawl_space")
    _, result = await _reconfigure(hass, entry, sub, "details")
    assert "joist_offset" in _fields(result)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"crawl_type": "vented", "joist_offset": 9.0}
    )
    assert entry.subentries[sub.subentry_id].data["joist_offset"] == pytest.approx(5.0)  # 9 °F difference = 5 K


@pytest.mark.parametrize(
    ("mode", "value", "expected"),
    [("f", 0.75, 0.75), ("cf", 2.0, 0.5), ("f", 1.2, "error"), ("cf", 0.5, "error"), ("f", 0.0, "error")],
)
async def test_reconfigure_calibration(hass: HomeAssistant, mode, value, expected) -> None:
    entry = await _site(hass)
    sub = await _space(hass, entry, details={"exterior_surface": "yes", "ground_contact": "none"})
    _, result = await _reconfigure(hass, entry, sub, "calibration")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"calibration_mode": mode, "calibration_value": value}
    )
    if expected == "error":
        assert result["errors"] == {"calibration_value": "calibration_out_of_range"}
    else:
        assert entry.subentries[sub.subentry_id].data["calibrated_f"] == pytest.approx(expected)


async def test_reconfigure_clear_calibration_and_accuracy(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    sub = await _space(hass, entry, details={"exterior_surface": "yes", "ground_contact": "none"})
    _, result = await _reconfigure(hass, entry, sub, "calibration")
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"calibration_mode": "f", "calibration_value": 0.6}
    )
    _, result = await _reconfigure(hass, entry, sub, "calibration")
    await hass.config_entries.subentries.async_configure(result["flow_id"], {"clear_calibration": True})
    data = entry.subentries[sub.subentry_id].data
    assert data["calibrated_f"] is None
    first = data["clear_calibration"]
    assert isinstance(first, str)  # a one-time request marker, applied once by the coordinator
    _, result = await _reconfigure(hass, entry, sub, "sensor_accuracy")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"air_sensor_rating_min": 5.0, "air_sensor_rating_max": 0.0}
    )
    assert result["errors"] == {"air_sensor_rating_max": "rating_out_of_range"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"rh_offset": -2.0, "air_sensor_rating_min": 0.0, "air_sensor_rating_max": 40.0}
    )
    data = entry.subentries[sub.subentry_id].data
    assert data["rh_offset"] == -2.0 and data["air_sensor_rating_max"] == 40.0


async def test_reconfigure_freshness_and_band_scheme(hass: HomeAssistant) -> None:
    entry = await _site(hass)
    sub = await _space(hass, entry, "attic")
    _, result = await _reconfigure(hass, entry, sub, "freshness")
    await hass.config_entries.subentries.async_configure(result["flow_id"], {"stale_sensor_override": 4.0})
    assert entry.subentries[sub.subentry_id].data["stale_sensor_override"] == 4 * c.HOUR_S.value
    _, result = await _reconfigure(hass, entry, sub, "band_scheme")
    await hass.config_entries.subentries.async_configure(result["flow_id"], {"band_scheme": "shifted"})
    assert entry.subentries[sub.subentry_id].data["band_scheme"] == "shifted"


# --- Static rules (HA §7.5; Test pitfalls) -----------------------------------------------------------


def test_no_reload_variant_helpers_in_source() -> None:
    src = "\n".join(p.read_text(encoding="utf-8") for p in INTEGRATION.rglob("*.py"))
    assert "async_update_reload_and_abort" not in src
    assert "OptionsFlowWithReload" not in src
    assert "suggested_area" not in src


def test_reconfigure_source_constant_used() -> None:
    assert SOURCE_RECONFIGURE == "reconfigure"
